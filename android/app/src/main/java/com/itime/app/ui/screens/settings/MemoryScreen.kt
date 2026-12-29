package com.itime.app.ui.screens.settings

import androidx.activity.compose.BackHandler
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.outlined.ArrowBack
import androidx.compose.material.icons.outlined.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.itime.app.data.remote.*
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.launch
import java.time.Instant
import java.time.ZoneId
import java.time.format.DateTimeFormatter

private val kinds = linkedMapOf(
    "preference" to "个人偏好", "constraint" to "固定限制",
    "goal" to "长期目标", "context" to "个人背景",
)

private data class Draft(
    val item: MemoryDto? = null,
    val suggestion: MemorySuggestion? = null,
)

private fun localDate(value: String): String = runCatching {
    Instant.parse(value).atZone(ZoneId.systemDefault())
        .format(DateTimeFormatter.ofPattern("MM-dd HH:mm"))
}.getOrDefault(value.take(10))

@OptIn(ExperimentalMaterial3Api::class)
@Composable
internal fun MemoryScreen(api: ItimeApi, back: () -> Unit) {
    val scope = rememberCoroutineScope()
    var settings by remember { mutableStateOf<MemorySettingsDto?>(null) }
    var records by remember { mutableStateOf(listOf<MemoryDto>()) }
    var cursor by remember { mutableStateOf<MemoryCursor?>(null) }
    var trash by remember { mutableStateOf(false) }
    var kind by remember { mutableStateOf<String?>(null) }
    var search by remember { mutableStateOf("") }
    var query by remember { mutableStateOf("") }
    var busy by remember { mutableStateOf(false) }
    var error by remember { mutableStateOf<String?>(null) }
    var draft by remember { mutableStateOf<Draft?>(null) }
    var deleting by remember { mutableStateOf<MemoryDto?>(null) }
    var suggestions by remember { mutableStateOf<MemorySuggestions?>(null) }
    val snack = remember { SnackbarHostState() }

    fun perform(block: suspend () -> Unit) {
        if (busy) return
        busy = true
        error = null
        scope.launch {
            try {
                block()
            } catch (cancel: CancellationException) {
                throw cancel
            } catch (failure: Exception) {
                error = if (failure is ApiException && failure.status == 409)
                    "内容已变化，请刷新后再试。" else failure.message ?: "连接失败，请重试。"
            } finally {
                busy = false
            }
        }
    }

    suspend fun fetch(append: Boolean = false) {
        if (!append) {
            records = emptyList()
            cursor = null
            suggestions = null
            settings = api.memorySettings()
        }
        val page = api.memories(trash, query, kind, if (append) cursor else null)
        records = (if (append) records + page.items else page.items).distinctBy { it.id }
        cursor = page.next_cursor
    }

    fun closeEditor() {
        if (!busy) {
            draft = null
            error = null
        }
    }

    fun changeTab(index: Int) {
        if (busy || trash == (index == 1)) return
        trash = index == 1
        search = ""
        query = ""
        kind = null
        perform { fetch() }
    }

    LaunchedEffect(api) { perform { fetch() } }
    BackHandler { if (draft != null) closeEditor() else if (!busy) back() }
    draft?.let { current ->
        MemoryEditor(current, busy, error, ::closeEditor) { body ->
            perform {
                api.writeMemory(current.item?.id, body)
                draft = null
                query = ""
                search = ""
                kind = null
                scope.launch { snack.showSnackbar("记忆已保存") }
                fetch()
            }
        }
        return
    }
    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("长期记忆") },
                navigationIcon = {
                    IconButton(onClick = back, enabled = !busy) {
                        Icon(Icons.AutoMirrored.Outlined.ArrowBack, "返回设置")
                    }
                },
                actions = {
                    IconButton(onClick = { perform { fetch() } }, enabled = !busy) {
                        Icon(Icons.Outlined.Refresh, "刷新")
                    }
                    if (!trash) IconButton(onClick = { draft = Draft() }, enabled = !busy) {
                        Icon(Icons.Outlined.Add, "添加记忆")
                    }
                },
            )
        },
        snackbarHost = { SnackbarHost(snack) },
    ) { padding ->
        LazyColumn(
            modifier = Modifier.fillMaxSize().padding(padding).imePadding(),
            contentPadding = PaddingValues(horizontal = 16.dp, vertical = 4.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            item {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Column(Modifier.weight(1f)) {
                        Text("使用长期记忆", style = MaterialTheme.typography.titleMedium)
                        Text(
                            when (settings?.enabled) {
                                true -> "已开启，与网页端共用"
                                false -> "已暂停，原有记忆会保留"
                                null -> "等待连接"
                            }, style = MaterialTheme.typography.bodySmall,
                        )
                    }
                    Switch(
                        checked = settings?.enabled == true, enabled = !busy && settings != null,
                        onCheckedChange = { enabled ->
                            val saved = settings ?: return@Switch
                            perform {
                                settings = api.toggleMemory(MemorySwitch(enabled, saved.version))
                                suggestions = null
                            }
                        },
                    )
                }
            }
            item {
                TabRow(selectedTabIndex = if (trash) 1 else 0) {
                    listOf("已保存", "回收站").forEachIndexed { index, label ->
                        Tab(
                            selected = trash == (index == 1), enabled = !busy,
                            onClick = { changeTab(index) }, text = { Text(label) },
                        )
                    }
                }
            }
            item {
                OutlinedTextField(
                    value = search, onValueChange = { search = it.take(200) },
                    modifier = Modifier.fillMaxWidth(), singleLine = true,
                    label = { Text("搜索标题、内容或标签") },
                    trailingIcon = {
                        IconButton(enabled = !busy, onClick = {
                            query = search.trim()
                            perform { fetch() }
                        }) { Icon(Icons.Outlined.Search, "搜索") }
                    },
                )
            }
            item {
                KindPicker(kind, enabled = !busy, all = true) {
                    kind = it
                    query = search.trim()
                    perform { fetch() }
                }
            }
            if (busy) item { LinearProgressIndicator(Modifier.fillMaxWidth()) }
            error?.let { item { Text(it, color = MaterialTheme.colorScheme.error) } }
            if (!trash && settings?.enabled == true) {
                item {
                    OutlinedButton(
                        onClick = { perform { suggestions = api.memorySuggestions() } },
                        enabled = !busy, modifier = Modifier.fillMaxWidth(),
                    ) {
                        Icon(Icons.Outlined.Insights, null)
                        Spacer(Modifier.width(8.dp))
                        Text("从任务与专注记录发现规律")
                    }
                }
                suggestions?.let { result ->
                    if (result.items.isEmpty()) item {
                        Text(when (result.reason) {
                            "time_zone" -> "请先在设置中选择时区。"
                            "paused" -> "记忆已暂停，请刷新。"
                            else -> "暂时没有新规律。近 28 天内至少需要 3 天、5 次相关记录。"
                        })
                    }
                    items(result.items) { suggestion ->
                        OutlinedCard(Modifier.fillMaxWidth()) {
                            Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                Text(suggestion.title, style = MaterialTheme.typography.titleMedium)
                                Text(suggestion.content)
                                Text(suggestion.evidence, style = MaterialTheme.typography.bodySmall)
                                TextButton(enabled = !busy, onClick = {
                                    draft = Draft(suggestion = suggestion)
                                }) { Text("查看并编辑") }
                            }
                        }
                    }
                }
            } else if (trash) item { Text("移入回收站后停止使用，30 天内可恢复。") }
            if (records.isEmpty() && !busy && error == null) item {
                Text(when {
                    query.isNotEmpty() || kind != null -> "没有匹配的记忆。"
                    trash -> "回收站为空。"
                    else -> "还没有记忆。点右上角的加号，添加第一条习惯。"
                }, style = MaterialTheme.typography.bodyMedium)
            }
            items(records, key = { it.id }) { record ->
                OutlinedCard(Modifier.fillMaxWidth()) {
                    Column(Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
                        Text(record.title, style = MaterialTheme.typography.titleMedium)
                        if (record.title != record.content) Text(record.content)
                        Text(
                            (listOfNotNull(kinds[record.kind]) + record.tags).joinToString(" · "),
                            style = MaterialTheme.typography.bodySmall,
                            color = MaterialTheme.colorScheme.primary,
                        )
                        val source = when (record.source_type) {
                            "ai_tool" -> "对话"
                            "review_proposal" -> "复盘"
                            else -> "手动保存"
                        }
                        Text(
                            if (trash) "保留至 " + (record.purge_after?.let(::localDate) ?: "到期清理")
                            else source + (record.last_used_at?.let { " · 最近使用 " + localDate(it) } ?: ""),
                            style = MaterialTheme.typography.bodySmall,
                        )
                        Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.End) {
                            if (trash) TextButton(enabled = !busy, onClick = {
                                perform { api.moveMemory(record, true); fetch() }
                            }) { Text("恢复") }
                            else {
                                TextButton(enabled = !busy, onClick = {
                                    draft = Draft(item = record)
                                }) { Text("编辑") }
                                TextButton(enabled = !busy, onClick = { deleting = record }) {
                                    Text("删除", color = MaterialTheme.colorScheme.error)
                                }
                            }
                        }
                    }
                }
            }
            if (cursor != null) item {
                TextButton(enabled = !busy, onClick = { perform { fetch(true) } }) { Text("加载更多") }
            }
        }
    }
    deleting?.let { record ->
        AlertDialog(
            onDismissRequest = { deleting = null },
            title = { Text("移入回收站？") },
            text = { Text("「${record.title}」将停止使用，30 天内可以恢复。") },
            confirmButton = {
                TextButton(onClick = {
                    deleting = null
                    perform { api.moveMemory(record, false); fetch() }
                }) { Text("确认移入") }
            },
            dismissButton = { TextButton(onClick = { deleting = null }) { Text("取消") } },
        )
    }
}

@Composable
private fun KindPicker(selected: String?, enabled: Boolean, all: Boolean, pick: (String?) -> Unit) {
    Row(
        Modifier.horizontalScroll(rememberScrollState()),
        horizontalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        if (all) FilterChip(selected == null, { pick(null) }, { Text("全部") }, enabled = enabled)
        kinds.forEach { (value, label) ->
            FilterChip(selected == value, { pick(value) }, { Text(label) }, enabled = enabled)
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun MemoryEditor(
    draft: Draft, busy: Boolean, error: String?, close: () -> Unit, save: (MemoryWrite) -> Unit,
) {
    var title by remember { mutableStateOf(draft.item?.title ?: draft.suggestion?.title.orEmpty()) }
    var content by remember { mutableStateOf(draft.item?.content ?: draft.suggestion?.content.orEmpty()) }
    var kind by remember { mutableStateOf(draft.item?.kind ?: draft.suggestion?.kind ?: "preference") }
    var tags by remember {
        mutableStateOf((draft.item?.tags ?: draft.suggestion?.tags.orEmpty()).joinToString("，"))
    }
    val parsed = tags.split(',', '，').map { it.trim() }.filter { it.isNotEmpty() }.distinct()
    val validTags = parsed.size <= 10 && parsed.all { it.length <= 24 }
    val request = remember(title, content, kind, tags) {
        MemoryWrite(kind, title.trim(), content.trim(), parsed, draft.item?.version)
    }
    Scaffold(topBar = {
        TopAppBar(
            title = { Text(if (draft.item == null) "添加记忆" else "编辑记忆") },
            navigationIcon = {
                IconButton(onClick = close, enabled = !busy) {
                    Icon(Icons.AutoMirrored.Outlined.ArrowBack, "取消")
                }
            },
        )
    }) { padding ->
        Column(
            Modifier.fillMaxSize().padding(padding).imePadding()
                .verticalScroll(rememberScrollState()).padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            KindPicker(kind, enabled = !busy, all = false) { if (it != null) kind = it }
            OutlinedTextField(
                title, { title = it.take(120) }, Modifier.fillMaxWidth(), enabled = !busy,
                label = { Text("标题") }, singleLine = true,
            )
            OutlinedTextField(
                content, { content = it.take(2000) }, Modifier.fillMaxWidth(), enabled = !busy,
                label = { Text("内容") }, minLines = 4,
            )
            OutlinedTextField(
                tags, { tags = it }, Modifier.fillMaxWidth(), enabled = !busy,
                label = { Text("标签（用逗号分隔）") }, isError = !validTags,
                supportingText = { if (!validTags) Text("最多 10 个标签，每个不超过 24 个字。") },
            )
            error?.let { Text(it, color = MaterialTheme.colorScheme.error) }
            Button(
                onClick = { save(request) },
                enabled = !busy && title.isNotBlank() && content.isNotBlank() && validTags,
                modifier = Modifier.fillMaxWidth(),
            ) { Text(if (busy) "保存中…" else "保存记忆") }
        }
    }
}
