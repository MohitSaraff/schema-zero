package com.helios.schemazero

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.helios.schemazero.data.BoardCard
import com.helios.schemazero.data.BoardThread
import com.helios.schemazero.data.CaseRepository
import com.helios.schemazero.data.CommsMessage
import com.helios.schemazero.data.MissionProgress
import com.helios.schemazero.data.QueryTab
import com.helios.schemazero.data.SaveDao
import com.helios.schemazero.data.Settings
import com.helios.schemazero.data.UnlockedCutscene
import com.helios.schemazero.media.AudioManager
import com.helios.schemazero.media.Bgm
import com.helios.schemazero.media.Haptic
import com.helios.schemazero.media.Haptics
import com.helios.schemazero.media.Sfx
import com.helios.schemazero.sandbox.BlockReason
import com.helios.schemazero.sandbox.CaseManifest
import com.helios.schemazero.sandbox.Checkpoint
import com.helios.schemazero.sandbox.CheckpointValidator
import com.helios.schemazero.sandbox.Ending
import com.helios.schemazero.sandbox.FinaleResult
import com.helios.schemazero.sandbox.QueryOutcome
import com.helios.schemazero.sandbox.SqlSandboxEngine
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharingStarted
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.flatMapLatest
import kotlinx.coroutines.flow.flowOf
import kotlinx.coroutines.flow.map
import kotlinx.coroutines.flow.stateIn
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import javax.inject.Inject

sealed interface Screen {
    data object Boot : Screen
    data object Home : Screen
    data object Archives : Screen
    data object Settings : Screen
    data object Briefing : Screen
    data object Workspace : Screen
    data object Debrief : Screen
    data object Daily : Screen
    data class Cutscene(val id: String, val then: Screen) : Screen
}

enum class WorkspaceTab { QUERY, BOARD, COMMS, DOSSIER }
enum class ResultMode { TABLE, BAR, LINE, PIE, KPI }

/** Frozen copy of a query result pinned to the board. */
@Serializable
data class EvidenceSnapshot(
    val sql: String,
    val columns: List<String>,
    val rows: List<List<String?>>,
    val totalRows: Int,
    val mode: String = "TABLE",
    val xCol: Int = 0,
    val yCol: Int = 1,
)

data class Toast(val text: String, val good: Boolean, val id: Long = System.nanoTime())

data class MissionUi(
    val manifest: CaseManifest? = null,
    val daily: Boolean = false,
    val activeTab: Int = 0,
    val outcome: QueryOutcome? = null,
    val lastSql: String = "",
    val running: Boolean = false,
    val mode: ResultMode = ResultMode.TABLE,
    val xCol: Int = 0,
    val yCol: Int = 1,
    val highlightedRows: Set<Int> = emptySet(),
    val hintsShown: Int = 0,
    val tutorialStep: Int = 0,
    val toast: Toast? = null,
    val ending: Ending? = null,
    val workspaceTab: WorkspaceTab = WorkspaceTab.QUERY,
    val inTransaction: Boolean = false,
    val justUnlocked: List<String> = emptyList(),
)

@OptIn(ExperimentalCoroutinesApi::class)
@HiltViewModel
class GameViewModel @Inject constructor(
    private val dao: SaveDao,
    val cases: CaseRepository,
    val audio: AudioManager,
    val haptics: Haptics,
) : ViewModel() {

    private val json = Json { ignoreUnknownKeys = true }
    private val _stack = MutableStateFlow<List<Screen>>(listOf(Screen.Boot))
    val screen: StateFlow<Screen> = _stack.map { it.last() }.stateIn(viewModelScope, SharingStarted.Eagerly, Screen.Boot)

    private val _ui = MutableStateFlow(MissionUi())
    val ui: StateFlow<MissionUi> = _ui.asStateFlow()
    private val missionId = MutableStateFlow<String?>(null)

    val settings: StateFlow<Settings> = dao.settings().map { it ?: Settings() }
        .stateIn(viewModelScope, SharingStarted.Eagerly, Settings())
    val allProgress: StateFlow<Map<String, MissionProgress>> = dao.allProgress().map { l -> l.associateBy { it.missionId } }
        .stateIn(viewModelScope, SharingStarted.Eagerly, emptyMap())
    val unlockedCutscenes: StateFlow<Set<String>> = dao.cutscenes().map { l -> l.map { it.id }.toSet() }
        .stateIn(viewModelScope, SharingStarted.Eagerly, emptySet())

    private fun <T> perMission(empty: T, f: (String) -> kotlinx.coroutines.flow.Flow<T>): StateFlow<T> =
        missionId.flatMapLatest { if (it == null) flowOf(empty) else f(it) }.stateIn(viewModelScope, SharingStarted.Eagerly, empty)

    val progress: StateFlow<MissionProgress?> = perMission(null) { dao.progress(it) }
    val tabs: StateFlow<List<QueryTab>> = perMission(emptyList()) { dao.tabs(it) }
    val cards: StateFlow<List<BoardCard>> = perMission(emptyList()) { dao.cards(it) }
    val threads: StateFlow<List<BoardThread>> = perMission(emptyList()) { dao.threads(it) }
    val comms: StateFlow<List<CommsMessage>> = perMission(emptyList()) { dao.comms(it) }

    private var engine: SqlSandboxEngine? = null
    private val engineLock = Mutex()
    private var clock: Job? = null

    init {
        viewModelScope.launch {
            settings.collect {
                audio.sfxVolume = it.sfxVolume
                audio.musicVolume = it.musicVolume
                haptics.enabled = it.haptics
            }
        }
    }

    // ---------- navigation ----------

    fun go(s: Screen) = _stack.update { it + s }
    fun replace(s: Screen) = _stack.update { it.dropLast(1) + s }
    private fun resetTo(vararg s: Screen) { _stack.value = s.toList() }

    /** Returns false when there is nothing left to pop (activity should finish). */
    fun back(): Boolean {
        val st = _stack.value
        if (st.size <= 1) return false
        val top = st.last()
        if (top is Screen.Workspace || top is Screen.Briefing || top is Screen.Debrief) return leaveMission().let { true }
        _stack.value = st.dropLast(1)
        return true
    }

    fun bootFinished() {
        val seen = settings.value.prologueSeen
        if (seen) resetTo(Screen.Home) else {
            updateSettings { it.copy(prologueSeen = true) }
            unlockCutscene("cutscene_prologue")
            resetTo(Screen.Cutscene("cutscene_prologue", Screen.Home))
        }
        audio.playMusic(Bgm.NIGHT_SHIFT)
    }

    fun cutsceneFinished(c: Screen.Cutscene) {
        audio.duck(false)
        // Replays launched from a screen already on the stack just pop back to it.
        _stack.update { st -> if (st.size >= 2 && st[st.size - 2] == c.then) st.dropLast(1) else st.dropLast(1) + c.then }
    }

    fun updateSettings(f: (Settings) -> Settings) = viewModelScope.launch {
        dao.saveSettings(f(dao.settingsNow() ?: Settings()))
    }

    private fun unlockCutscene(id: String) = viewModelScope.launch { dao.unlockCutscene(UnlockedCutscene(id, System.currentTimeMillis())) }

    fun isUnlocked(m: CaseManifest): Boolean {
        val idx = cases.manifests.indexOf(m)
        return idx == 0 || allProgress.value[cases.manifests[idx - 1].id]?.status == MissionProgress.STATUS_SOLVED
    }

    // ---------- mission lifecycle ----------

    fun openMission(id: String, daily: Boolean = false) = viewModelScope.launch {
        val m = cases.manifest(id)
        var p = dao.progressNow(id)
        val fresh = p == null
        if (p == null) {
            p = MissionProgress(id)
            dao.saveProgress(p)
        }
        // A solved write-mode case reopens from a pristine copy; otherwise the sandbox copy is reused.
        val reset = m.writeMode && (fresh || p.status == MissionProgress.STATUS_SOLVED)
        engineLock.withLock {
            withContext(Dispatchers.IO) { engine?.close() }
            engine = cases.openSandbox(m, m.unlockedTables(p.completed), reset)
        }
        if (dao.tabsNow(id).isEmpty()) dao.addTab(QueryTab(missionId = id, position = 0, title = "Query 1"))
        if (dao.cardsNow(id).none { it.kind == "BRIEF" }) {
            dao.addCard(BoardCard(missionId = id, kind = "BRIEF", title = m.title, payload = m.dossier.summary, x = 20f, y = 20f))
        }
        missionId.value = id
        _ui.value = MissionUi(manifest = m, daily = daily, activeTab = p.activeTab)
        audio.playMusic(Bgm.forAct(m.act))
        startClock()
        val start: Screen = if (p.briefingSeen || daily) Screen.Workspace else Screen.Briefing
        val intro = m.introCutscene
        if (fresh && intro != null && !daily && intro !in unlockedCutscenes.value) {
            unlockCutscene(intro)
            audio.duck(true)
            resetTo(Screen.Home, Screen.Cutscene(intro, start))
        } else resetTo(Screen.Home, start)
        if (fresh) fireComms("case_start", "")
    }

    fun briefingDone() = viewModelScope.launch {
        saveProgress { it.copy(briefingSeen = true) }
        replace(Screen.Workspace)
    }

    fun leaveMission() {
        clock?.cancel()
        missionId.value = null
        audio.playMusic(Bgm.NIGHT_SHIFT)
        resetTo(Screen.Home)
    }

    fun resetMission() = viewModelScope.launch {
        val id = missionId.value ?: return@launch
        dao.clearTabs(id); dao.clearCards(id); dao.clearThreads(id); dao.clearComms(id); dao.clearProgress(id)
        openMission(id)
    }

    private fun startClock() {
        clock?.cancel()
        clock = viewModelScope.launch {
            while (true) {
                delay(5000)
                if (screen.value is Screen.Workspace) saveProgress { if (it.status == MissionProgress.STATUS_ACTIVE) it.copy(elapsedMs = it.elapsedMs + 5000) else it }
            }
        }
    }

    private suspend fun saveProgress(f: (MissionProgress) -> MissionProgress) {
        val id = missionId.value ?: return
        dao.saveProgress(f(dao.progressNow(id) ?: MissionProgress(id)))
    }

    val currentCheckpoint: Checkpoint?
        get() {
            val m = _ui.value.manifest ?: return null
            val done = progress.value?.completed ?: emptySet()
            return m.checkpoints.firstOrNull { it.id !in done }
        }

    // ---------- query tabs ----------

    fun selectTab(i: Int) {
        _ui.update { it.copy(activeTab = i) }
        viewModelScope.launch { saveProgress { it.copy(activeTab = i) } }
    }

    fun addTab() = viewModelScope.launch {
        val id = missionId.value ?: return@launch
        val n = tabs.value.size
        if (n >= 6) return@launch
        val num = (tabs.value.mapNotNull { it.title.removePrefix("Query ").toIntOrNull() }.maxOrNull() ?: 0) + 1
        dao.addTab(QueryTab(missionId = id, position = (tabs.value.maxOfOrNull { it.position } ?: 0) + 1, title = "Query $num"))
        selectTab(n)
    }

    fun closeTab(tab: QueryTab) = viewModelScope.launch {
        if (tabs.value.size <= 1) return@launch
        dao.deleteTab(tab.id)
        selectTab((_ui.value.activeTab - 1).coerceAtLeast(0))
    }

    fun saveSql(tabId: Long, sql: String) = viewModelScope.launch { dao.setTabSql(tabId, sql) }

    // ---------- running SQL ----------

    fun run(sql: String) {
        val e = engine ?: return
        if (_ui.value.running || sql.isBlank()) return
        _ui.update { it.copy(running = true, toast = null) }
        audio.play(Sfx.QUERY_RUN)
        viewModelScope.launch {
            val out = withContext(Dispatchers.IO) { engineLock.withLock { e.execute(sql) } }
            val inTx = withContext(Dispatchers.IO) { runCatching { e.inTransaction }.getOrDefault(false) }
            _ui.update {
                it.copy(running = false, outcome = out, lastSql = sql, highlightedRows = emptySet(), inTransaction = inTx,
                    xCol = 0, yCol = firstNumericColumn(out), mode = if (out.ok) it.mode else ResultMode.TABLE)
            }
            val before = progress.value?.noise ?: 0
            val after = (before + out.noise.delta).coerceIn(0, 100)
            saveProgress { it.copy(queries = it.queries + 1, noise = after) }
            if (!out.ok) {
                audio.play(Sfx.ERROR_THUD)
                haptics.perform(Haptic.ERROR)
                if (out.block == BlockReason.READ_ONLY || out.block == BlockReason.FORBIDDEN) fireComms("write_blocked", "")
            } else {
                out.tablesTouched.forEach { fireComms("table_queried", it) }
                fireResultComms(out)
            }
            if (out.noise.delta > 0) {
                _ui.value.manifest?.comms?.filter { it.`when`.type == "noise_above" }?.forEach { t ->
                    val limit = t.`when`.value.toIntOrNull() ?: 101
                    if (after >= limit) fireComms("noise_above", t.`when`.value)
                }
                if (out.noise.delta >= 10) toast("Noise +${out.noise.delta}: ${out.noise.reason}", false)
            }
        }
    }

    private fun firstNumericColumn(out: QueryOutcome): Int {
        val row = out.rows.firstOrNull() ?: return 0
        val i = row.indices.firstOrNull { it > 0 && row[it]?.toDoubleOrNull() != null }
        return i ?: row.indices.firstOrNull { row[it]?.toDoubleOrNull() != null } ?: 0
    }

    fun setMode(m: ResultMode) = _ui.update { it.copy(mode = m) }
    fun setAxes(x: Int, y: Int) = _ui.update { it.copy(xCol = x, yCol = y) }
    fun toggleRow(i: Int) = _ui.update { it.copy(highlightedRows = if (i in it.highlightedRows) it.highlightedRows - i else it.highlightedRows + i) }
    fun setWorkspaceTab(t: WorkspaceTab) {
        _ui.update { it.copy(workspaceTab = t) }
        if (t == WorkspaceTab.COMMS) markCommsRead()
    }
    fun toast(text: String, good: Boolean) = _ui.update { it.copy(toast = Toast(text, good)) }
    fun clearToast() = _ui.update { it.copy(toast = null) }
    fun clearUnlockBanner() = _ui.update { it.copy(justUnlocked = emptyList()) }

    fun showHint() {
        val cp = currentCheckpoint ?: return
        if (_ui.value.hintsShown >= cp.hints.size) return
        _ui.update { it.copy(hintsShown = it.hintsShown + 1) }
        viewModelScope.launch { saveProgress { it.copy(hintsUsed = it.hintsUsed + 1) } }
    }

    fun tutorialNext() = _ui.update { it.copy(tutorialStep = it.tutorialStep + 1) }

    // ---------- checkpoints ----------

    fun verify() {
        val cp = currentCheckpoint
        val out = _ui.value.outcome
        val m = _ui.value.manifest ?: return
        if (cp == null) return toast(if (m.finale != null) "All checkpoints verified. Contain the swarm, then press KILL SWITCH." else "All checkpoints verified. Close the case on the Board.", true)
        if (out == null || !out.ok) return fail("Run a query first. Verification reads your current result.")
        val verdict = CheckpointValidator.validate(cp.validation, out.rows, out.totalRows)
        if (!verdict.passed) return fail(listOf(verdict.reason, cp.failHint).filter { it.isNotBlank() }.joinToString(" "))
        viewModelScope.launch {
            val done = (progress.value?.completed ?: emptySet()) + cp.id
            saveProgress { it.copy(completedCheckpoints = done.joinToString(",")) }
            val unlocked = m.unlockedTables(done)
            val newly = (unlocked - (engine?.unlockedTables ?: emptySet())).sorted()
            engine?.unlockedTables = unlocked
            audio.play(Sfx.CHECKPOINT_PASS)
            haptics.perform(Haptic.SUCCESS)
            _ui.update { it.copy(hintsShown = 0, tutorialStep = 0, justUnlocked = newly, toast = Toast("Checkpoint verified: ${cp.title}", true)) }
            if (newly.isNotEmpty()) {
                delay(450)
                audio.play(Sfx.CLEARANCE_UNLOCK)
            }
            fireComms("checkpoint", cp.id)
            if (done.size == m.checkpoints.size && m.accusation == null && m.finale == null) solve(null)
        }
    }

    private fun fail(msg: String) {
        audio.play(Sfx.ERROR_THUD)
        haptics.perform(Haptic.ERROR)
        toast(msg, false)
    }

    /** Board-based closure: the culprit must be backed by pinned evidence and connected threads. */
    fun accuse(choice: String) {
        val m = _ui.value.manifest ?: return
        val acc = m.accusation ?: return
        if (currentCheckpoint != null) return fail("Verify every checkpoint before closing the case.")
        val evidence = cards.value.filter { it.kind == "TABLE" || it.kind == "CHART" }
        if (evidence.none { it.payload.contains(acc.evidenceValue, ignoreCase = true) }) {
            return fail("No pinned evidence names ${acc.evidenceValue}. Run the query that proves it and PIN TO BOARD.")
        }
        if (threads.value.size < acc.requiredThreads) {
            return fail("Connect your evidence: ${acc.requiredThreads} thread${if (acc.requiredThreads == 1) "" else "s"} needed, ${threads.value.size} on the board.")
        }
        if (!choice.equals(acc.culprit, ignoreCase = true)) {
            viewModelScope.launch { saveProgress { it.copy(noise = (it.noise + 10).coerceAtMost(100)) } }
            return fail("The evidence does not support that. Noise +10.")
        }
        viewModelScope.launch { solve(null) }
    }

    fun killSwitch() {
        val e = engine ?: return
        viewModelScope.launch {
            if (currentCheckpoint != null) return@launch fail("Verify every checkpoint before the kill switch.")
            when (val r = withContext(Dispatchers.IO) { engineLock.withLock { e.resolveFinale() } }) {
                is FinaleResult.NotReady -> fail(r.message)
                is FinaleResult.Resolved -> solve(r.ending)
            }
        }
    }

    private suspend fun solve(ending: Ending?) {
        val m = _ui.value.manifest ?: return
        if (!_ui.value.daily) saveProgress { it.copy(status = MissionProgress.STATUS_SOLVED, endingId = ending?.id ?: it.endingId) }
        _ui.update { it.copy(ending = ending) }
        val cut = ending?.cutscene ?: m.outroCutscene
        if (cut != null) {
            unlockCutscene(cut)
            audio.duck(true)
            resetTo(Screen.Home, Screen.Cutscene(cut, Screen.Debrief))
        } else resetTo(Screen.Home, Screen.Debrief)
    }

    fun stampLanded() {
        audio.play(Sfx.STAMP_SLAM)
        haptics.perform(Haptic.STAMP)
    }

    fun nextMission() {
        val m = _ui.value.manifest ?: return leaveMission()
        val next = cases.next(m.id)
        if (next == null) leaveMission() else openMission(next.id)
    }

    // ---------- daily breach ----------

    data class DailyUi(val manifest: CaseManifest, val checkpoint: Checkpoint, val outcome: QueryOutcome? = null, val running: Boolean = false,
        val solved: Boolean = false, val message: String = "")

    private val _daily = MutableStateFlow<DailyUi?>(null)
    val daily: StateFlow<DailyUi?> = _daily.asStateFlow()
    private var dailyEngine: SqlSandboxEngine? = null
    private fun today(): Long = (System.currentTimeMillis() + java.util.TimeZone.getDefault().getOffset(System.currentTimeMillis())) / 86_400_000L

    /** One replayable checkpoint per day, drawn from incidents the player has already closed. */
    fun openDaily() = viewModelScope.launch {
        val day = today()
        val pool = cases.manifests.filter { !it.writeMode && allProgress.value[it.id]?.status == MissionProgress.STATUS_SOLVED }
            .ifEmpty { listOf(cases.manifests.first()) }
        val m = pool[(day % pool.size).toInt()]
        val cp = m.checkpoints[((day / pool.size) % m.checkpoints.size).toInt()]
        withContext(Dispatchers.IO) { dailyEngine?.close() }
        dailyEngine = cases.openSandbox(m, m.tables.map { it.name }.toSet() - m.revokedTables.toSet(), slot = "daily_breach")
        _daily.value = DailyUi(m, cp, solved = settings.value.dailySolvedDay == day)
        go(Screen.Daily)
    }

    fun runDaily(sql: String) {
        val e = dailyEngine ?: return
        val d = _daily.value ?: return
        if (d.running || sql.isBlank()) return
        _daily.value = d.copy(running = true, message = "")
        audio.play(Sfx.QUERY_RUN)
        viewModelScope.launch {
            val out = withContext(Dispatchers.IO) { e.execute(sql) }
            val verdict = if (out.ok) CheckpointValidator.validate(d.checkpoint.validation, out.rows, out.totalRows) else null
            val pass = verdict?.passed == true
            if (pass) {
                audio.play(Sfx.CHECKPOINT_PASS); haptics.perform(Haptic.SUCCESS)
                updateSettings { it.copy(dailySolvedDay = today()) }
            } else if (!out.ok) { audio.play(Sfx.ERROR_THUD); haptics.perform(Haptic.ERROR) }
            _daily.value = d.copy(running = false, outcome = out, solved = d.solved || pass,
                message = if (pass) "Breach traced. Come back tomorrow." else if (out.ok) listOf(verdict?.reason.orEmpty(), d.checkpoint.failHint).filter { it.isNotBlank() }.joinToString(" ") else "")
        }
    }

    // ---------- board ----------

    fun pinResult() {
        val u = _ui.value
        val out = u.outcome ?: return
        val id = missionId.value ?: return
        if (!out.ok || out.columns.isEmpty()) return
        // An unfiltered pin keeps the rows naming the case's key evidence, not just the first page.
        val key = u.manifest?.accusation?.evidenceValue
        val keyed = if (key == null) out.rows else out.rows.sortedByDescending { r -> r.any { it?.contains(key, ignoreCase = true) == true } }
        val picked = if (u.highlightedRows.isEmpty()) keyed.take(8) else u.highlightedRows.sorted().mapNotNull { out.rows.getOrNull(it) }.take(12)
        val chart = u.mode != ResultMode.TABLE
        val snap = EvidenceSnapshot(u.lastSql.trim(), out.columns, if (chart) (if (out.rows.size > 24) keyed else out.rows).take(24) else picked, out.totalRows, u.mode.name, u.xCol, u.yCol)
        viewModelScope.launch {
            val n = cards.value.size
            val tables = out.tablesTouched.sorted().joinToString(" + ").ifBlank { "result" }
            dao.addCard(BoardCard(missionId = id, kind = if (chart) "CHART" else "TABLE", title = tables,
                payload = json.encodeToString(EvidenceSnapshot.serializer(), snap), x = 20f + ((n - 1).coerceAtLeast(0) % 2) * 240f, y = 250f + ((n - 1).coerceAtLeast(0) / 2) * 215f))
            audio.play(Sfx.PAPER_PIN)
            haptics.perform(Haptic.PIN)
            toast("Pinned to board", true)
        }
    }

    fun snapshot(card: BoardCard): EvidenceSnapshot? = runCatching { json.decodeFromString(EvidenceSnapshot.serializer(), card.payload) }.getOrNull()

    fun addNote(text: String, x: Float, y: Float, color: String = "YELLOW") = viewModelScope.launch {
        val id = missionId.value ?: return@launch
        dao.addCard(BoardCard(missionId = id, kind = "NOTE", title = "Note", payload = text, x = x, y = y, color = color))
        audio.play(Sfx.PAPER_PIN)
        haptics.perform(Haptic.PIN)
    }

    fun editNote(card: BoardCard, text: String) = viewModelScope.launch { dao.updateCard(card.copy(payload = text)) }
    fun moveCard(id: Long, x: Float, y: Float) = viewModelScope.launch { dao.moveCard(id, x, y) }

    fun deleteCard(card: BoardCard) = viewModelScope.launch {
        if (card.kind == "BRIEF") return@launch
        dao.deleteThreadsOf(card.id)
        dao.deleteCard(card.id)
    }

    fun addThread(from: Long, to: Long, color: String) = viewModelScope.launch {
        val id = missionId.value ?: return@launch
        if (from == to || threads.value.any { (it.fromCard == from && it.toCard == to) || (it.fromCard == to && it.toCard == from) }) return@launch
        dao.addThread(BoardThread(missionId = id, fromCard = from, toCard = to, color = color))
        audio.play(Sfx.THREAD_SNAP)
        haptics.perform(Haptic.TICK)
    }

    fun deleteThread(t: BoardThread) = viewModelScope.launch { dao.deleteThread(t.id) }

    // ---------- comms ----------

    private fun markCommsRead() = viewModelScope.launch { missionId.value?.let { dao.markCommsRead(it) } }

    private suspend fun fireResultComms(out: QueryOutcome) {
        val m = _ui.value.manifest ?: return
        m.comms.filter { it.`when`.type == "result_contains" }.forEach { t ->
            val v = t.`when`.value
            if (out.rows.any { r -> r.any { it != null && it.contains(v, ignoreCase = true) } }) fireComms("result_contains", v)
        }
    }

    private suspend fun fireComms(type: String, value: String) {
        val m = _ui.value.manifest ?: return
        val id = missionId.value ?: return
        m.comms.forEachIndexed { i, t ->
            if (t.`when`.type != type || !t.`when`.value.equals(value, ignoreCase = true)) return@forEachIndexed
            val key = "$i"
            if (dao.commsFired(id, key) > 0) return@forEachIndexed
            val read = _ui.value.workspaceTab == WorkspaceTab.COMMS && screen.value is Screen.Workspace
            dao.addComms(CommsMessage(missionId = id, sender = t.sender, portrait = t.portrait, message = t.message,
                sentAt = System.currentTimeMillis(), read = read, triggerKey = key))
            audio.play(if (t.portrait.contains("glitch") || t.portrait.contains("rogue")) Sfx.GLITCH_BURST else Sfx.COMMS_PING, 0.7f)
        }
    }

    override fun onCleared() {
        engine?.close()
        dailyEngine?.close()
        audio.stopMusic()
    }
}
