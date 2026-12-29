package com.itime.app.data.remote

import kotlinx.serialization.Serializable
import java.util.UUID

@Serializable
data class MemoryDto(
    val id: String,
    val version: Int,
    val kind: String,
    val title: String,
    val content: String,
    val tags: List<String> = emptyList(),
    val source_type: String = "manual",
    val last_used_at: String? = null,
    val purge_after: String? = null,
)

@Serializable
data class MemoryCursor(val before_time: String, val before_id: String)

@Serializable
data class MemoryPage(val items: List<MemoryDto>, val next_cursor: MemoryCursor? = null)

@Serializable
data class MemorySettingsDto(val enabled: Boolean, val version: Int)

@Serializable
data class MemorySettingsEnvelope(val settings: MemorySettingsDto)

@Serializable
data class MemoryEnvelope(val memory: MemoryDto)

@Serializable
data class MemorySuggestion(
    val kind: String,
    val title: String,
    val content: String,
    val tags: List<String>,
    val evidence: String,
)

@Serializable
data class MemorySuggestions(val items: List<MemorySuggestion>, val reason: String)

@Serializable
data class MemoryWrite(
    val kind: String,
    val title: String,
    val content: String,
    val tags: List<String>,
    val expected_version: Int? = null,
    val operation_id: String = UUID.randomUUID().toString(),
)

@Serializable
data class MemoryAction(
    val expected_version: Int,
    val operation_id: String = UUID.randomUUID().toString(),
)

@Serializable
data class MemorySwitch(
    val enabled: Boolean,
    val expected_version: Int,
    val operation_id: String = UUID.randomUUID().toString(),
)
