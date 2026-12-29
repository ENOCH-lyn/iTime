package com.itime.app.data.repository

import com.itime.app.data.remote.AiConversationCreateBody
import com.itime.app.data.remote.AiConversationDto
import com.itime.app.data.remote.AiConversationEnvelope
import com.itime.app.data.remote.AiConversationListDto
import com.itime.app.data.remote.AiMessageCreateBody
import com.itime.app.data.remote.AiMessageDto
import com.itime.app.data.remote.AiMessageEnvelope
import com.itime.app.data.remote.AiProposalActionBody
import com.itime.app.data.remote.AiToolProposalDto
import com.itime.app.data.remote.ItimeApi
import kotlinx.coroutines.delay
import kotlinx.serialization.json.jsonPrimitive
import java.util.UUID

/**
 * AI conversation is intentionally online-only: the server owns the model
 * endpoint, budget checks and the background worker.
 *
 * Agent writes use the approval flow: the reply carries a tool proposal, the
 * user decides in the chat sheet, and an approved proposal is applied on the
 * server which then resumes the agent run.
 */
class AiRepository(private val api: ItimeApi) {

    suspend fun ensureConversation(): AiConversationDto {
        val list: AiConversationListDto = api.getAiConversations(limit = 1)
        list.items.firstOrNull()?.let { return it }
        return api.createAiConversation(
            AiConversationCreateBody(operation_id = UUID.randomUUID().toString()),
        ).conversation
    }

    suspend fun createConversation(): AiConversationDto = api.createAiConversation(
        AiConversationCreateBody(
            operation_id = UUID.randomUUID().toString(),
            title = "新对话",
        ),
    ).conversation

    suspend fun messages(conversationId: String): List<AiMessageDto> =
        api.aiMessages(conversationId).items.sortedBy { it.sequence }

    /** 上传对话图片，返回服务端 media_id（消息用 image_media_id 引用）。 */
    suspend fun uploadImage(bytes: ByteArray, filename: String, contentType: String): String {
        val response = api.uploadAiImage(bytes, filename, contentType)
        val mediaId = response.media_id.trim()
        if (mediaId.isEmpty()) {
            throw com.itime.app.data.remote.ApiException(
                code = "image_upload_failed",
                message = "图片上传没有返回凭据，请重试。",
                status = 502,
            )
        }
        return mediaId
    }

    /** PDF/Word/文本附件抽出纯文本，由调用方拼进消息内容。 */
    suspend fun extractDocument(bytes: ByteArray, filename: String, contentType: String): String {
        val extracted = api.extractAiDocument(bytes, filename, contentType)
        return extracted.text.trim().ifEmpty {
            throw com.itime.app.data.remote.ApiException(
                code = "document_empty",
                message = "这个文件里没有可用文字，换一个文件或直接描述需求。",
                status = 200,
            )
        }
    }

    /**
     * Sends one user message in agent mode and waits for the reply.
     *
     * ``response_mode=auto`` lets the server run the tool-calling agent; the
     * reply appears once the job finishes, and a pending write shows up as a
     * tool proposal id in the job output.
     */
    suspend fun send(
        conversation: AiConversationDto,
        content: String,
        imageMediaId: String? = null,
        onProgress: suspend (List<AiMessageDto>) -> Unit = {},
    ): List<AiMessageDto> {
        val body = AiMessageCreateBody(
            operation_id = UUID.randomUUID().toString(),
            expected_conversation_version = conversation.version,
            content = content,
            response_mode = "auto",
            image_media_id = imageMediaId,
        )
        // Capture the baseline *before* posting, otherwise the server may
        // already have projected the new reply into the "accepted" snapshot and
        // the poller would mistake an old reply for a fresh one.
        val baselineIds = api.aiMessages(conversation.id).items.map { it.id }.toSet()
        val accepted: AiMessageEnvelope = api.sendAiMessage(conversation.id, body)
        var latest = if (accepted.messages.any { it.role == "assistant" && it.status == "complete" }) {
            api.aiMessages(conversation.id).items
        } else accepted.messages.ifEmpty {
            api.aiMessages(conversation.id).items
        }.sortedBy { it.sequence }
        onProgress(latest)
        val startedAt = System.currentTimeMillis()
        repeat(180) { attempt ->
            val freshAssistant = latest.lastOrNull {
                it.id !in baselineIds && it.role == "assistant"
            }
            val ready = freshAssistant != null &&
                (freshAssistant.status == "complete" || freshAssistant.content.isNotBlank())
            if (ready || System.currentTimeMillis() - startedAt > 90_000) return latest
            delay(if (attempt < 10) 800 else 1500)
            latest = api.aiMessages(conversation.id).items.sortedBy { it.sequence }
            onProgress(latest)
        }
        return latest
    }

    /** Reads the approval card for one assistant reply, if it queued a write. */
    suspend fun proposalFor(message: AiMessageDto): AiToolProposalDto? {
        val output = message.job?.output ?: return null
        val proposalId = runCatching {
            output["proposal_id"]?.jsonPrimitive?.content
        }.getOrNull()?.takeIf { it.isNotBlank() } ?: return null
        return runCatching { api.aiToolProposal(proposalId) }.getOrNull()
    }

    /**
     * Applies or rejects a proposal and waits for the resumed run to finish.
     * Returns the refreshed message list.
     */
    suspend fun decide(
        conversationId: String,
        proposal: AiToolProposalDto,
        approve: Boolean,
        knownMessages: Int,
        onProgress: suspend (List<AiMessageDto>) -> Unit = {},
    ): List<AiMessageDto> {
        val body = AiProposalActionBody(
            operation_id = UUID.randomUUID().toString(),
            expected_proposal_version = proposal.version,
        )
        if (approve) {
            api.applyAiToolProposal(proposal.id, body)
        } else {
            api.rejectAiToolProposal(proposal.id, body)
        }
        var latest = api.aiMessages(conversationId).items.sortedBy { it.sequence }
        onProgress(latest)
        repeat(60) { attempt ->
            val last = latest.lastOrNull()
            val settled = last != null && last.role == "assistant" && last.status == "complete"
            if (latest.size > knownMessages && settled) return latest
            delay(if (attempt < 10) 600 else 1200)
            latest = api.aiMessages(conversationId).items.sortedBy { it.sequence }
            onProgress(latest)
        }
        return latest
    }
}
