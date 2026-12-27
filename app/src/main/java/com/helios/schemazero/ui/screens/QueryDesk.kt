package com.helios.schemazero.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.isImeVisible
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.RectangleShape
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.helios.schemazero.GameViewModel
import com.helios.schemazero.R
import com.helios.schemazero.ResultMode
import com.helios.schemazero.sandbox.CaseManifest
import com.helios.schemazero.ui.components.Highlighted
import com.helios.schemazero.ui.components.InkButton
import com.helios.schemazero.ui.components.InkChip
import com.helios.schemazero.ui.components.KpiSummary
import com.helios.schemazero.ui.components.ResultChart
import com.helios.schemazero.ui.components.ResultGrid
import com.helios.schemazero.ui.components.SqlAccessoryBar
import com.helios.schemazero.ui.components.SqlEditor
import com.helios.schemazero.ui.components.SqlHighlighter
import com.helios.schemazero.ui.components.Tape
import com.helios.schemazero.ui.components.insert
import com.helios.schemazero.ui.components.paper
import com.helios.schemazero.ui.components.seriesOf
import com.helios.schemazero.ui.theme.Desk
import com.helios.schemazero.ui.theme.Inter
import com.helios.schemazero.ui.theme.JetBrainsMono
import com.helios.schemazero.ui.theme.Newsreader
import kotlinx.coroutines.delay

/**
 * The SQL desk: goal slip, query tabs, paper editor, accessory bar and results.
 * [embedded] is the slide-over console used on the Investigation Board.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
fun QueryDesk(vm: GameViewModel, modifier: Modifier = Modifier, embedded: Boolean = false) {
    val ui by vm.ui.collectAsState()
    val tabs by vm.tabs.collectAsState()
    val progress by vm.progress.collectAsState()
    val m = ui.manifest ?: return
    val c = Desk.colors
    val keyboard = LocalSoftwareKeyboardController.current
    val clipboard = LocalClipboardManager.current
    val done = progress?.completed ?: emptySet()
    val cp = m.checkpoints.firstOrNull { it.id !in done }
    val tab = tabs.getOrNull(ui.activeTab.coerceIn(0, (tabs.size - 1).coerceAtLeast(0)))
    var text by remember(tab?.id) { mutableStateOf(TextFieldValue(tab?.sql.orEmpty())) }
    var showSchema by remember { mutableStateOf(false) }
    var showHelp by remember { mutableStateOf(false) }
    var goalOpen by rememberSaveable { mutableStateOf(true) }
    // While the keyboard is up the editor owns the screen: goal body, tutorial slip and results fold away.
    val typing = WindowInsets.isImeVisible

    LaunchedEffect(text.text, tab?.id) {
        val t = tab ?: return@LaunchedEffect
        if (text.text != t.sql) {
            delay(400)
            vm.saveSql(t.id, text.text)
        }
    }
    val tutorial = m.tutorials.firstOrNull { it.checkpoint == cp?.id }
    val step = tutorial?.steps?.getOrNull(ui.tutorialStep)

    Column(modifier.padding(horizontal = 10.dp)) {
        Spacer(Modifier.height(8.dp))
        // ---- goal slip ----
        if (!embedded) {
            Column(Modifier.fillMaxWidth().padding(end = 4.dp, bottom = 4.dp).paper(c.paper, c.border, c.shadow, 4.dp)) {
                Row(Modifier.fillMaxWidth().clickable { goalOpen = !goalOpen }.padding(horizontal = 10.dp, vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                    Highlighted(if (cp == null) "ALL VERIFIED" else "GOAL ${m.checkpoints.indexOf(cp) + 1}/${m.checkpoints.size}")
                    Text(cp?.title ?: if (m.finale != null) "Contain the swarm" else "Close the case on the Board", fontFamily = Newsreader, fontWeight = FontWeight.SemiBold, fontSize = 16.sp,
                        color = c.ink, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.weight(1f).padding(horizontal = 8.dp))
                    Text(if (goalOpen) "▴" else "▾", color = c.ink, fontSize = 14.sp)
                }
                if (goalOpen && !typing) {
                    Column(Modifier.padding(start = 10.dp, end = 10.dp, bottom = 10.dp)) {
                        Text(cp?.goal ?: (m.finale?.prompt ?: m.accusation?.prompt ?: "Every checkpoint is verified."), fontFamily = JetBrainsMono, fontSize = 12.sp, lineHeight = 17.sp, color = c.ink)
                        if (cp != null && cp.expectedShape.isNotEmpty()) {
                            // Expected-shape wireframe: the columns a good answer has.
                            Row(Modifier.padding(top = 8.dp).horizontalScroll(rememberScrollState()), verticalAlignment = Alignment.CenterVertically) {
                                Text("SHAPE", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 9.sp, letterSpacing = 1.sp, color = c.inkSoft, modifier = Modifier.padding(end = 6.dp))
                                cp.expectedShape.forEach {
                                    Text(it, fontFamily = JetBrainsMono, fontSize = 10.sp, color = c.inkSoft, modifier = Modifier.border(1.dp, c.inkSoft).padding(horizontal = 6.dp, vertical = 3.dp))
                                }
                            }
                        }
                        if (cp != null) {
                            cp.hints.take(ui.hintsShown).forEach {
                                Text("↳ $it", fontFamily = JetBrainsMono, fontSize = 11.sp, lineHeight = 16.sp, color = c.crimson, modifier = Modifier.padding(top = 6.dp))
                            }
                            if (ui.hintsShown < cp.hints.size) {
                                Text("NEED A HINT? (${cp.hints.size - ui.hintsShown} left)", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 0.8.sp,
                                    color = c.inkSoft, modifier = Modifier.padding(top = 8.dp).clickable { vm.showHint() })
                            }
                        }
                    }
                }
            }
            // ---- taped tutorial hint ----
            if (step != null && !typing && goalOpen) {
                Box(Modifier.padding(top = 10.dp)) {
                    Column(Modifier.fillMaxWidth().padding(end = 3.dp, bottom = 3.dp).paper(if (c.isDark) c.paperAlt else androidx.compose.ui.graphics.Color(0xFFFFF6CF), c.border, c.shadow, 3.dp, 1.5.dp).padding(10.dp)) {
                        Text("AURA  ·  STEP ${ui.tutorialStep + 1}/${tutorial.steps.size}", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 9.sp, letterSpacing = 1.sp, color = c.cyan)
                        Text(step.text, fontFamily = JetBrainsMono, fontSize = 12.sp, lineHeight = 17.sp, color = c.ink, modifier = Modifier.padding(top = 3.dp))
                        if (step.ghostSql.isNotBlank()) {
                            Text(SqlHighlighter.highlight(step.ghostSql, c), fontFamily = JetBrainsMono, fontSize = 11.sp, lineHeight = 16.sp, color = c.inkSoft, modifier = Modifier.padding(top = 6.dp))
                        }
                        Row(Modifier.padding(top = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                            if (step.ghostSql.isNotBlank()) InkChip("INSERT", {
                                text = text.copy(selection = androidx.compose.ui.text.TextRange(text.text.length)).let {
                                    if (it.text.isBlank()) TextFieldValue(step.ghostSql + "\n", androidx.compose.ui.text.TextRange(step.ghostSql.length + 1))
                                    else TextFieldValue(it.text.trimEnd() + "\n" + step.ghostSql + "\n", androidx.compose.ui.text.TextRange(it.text.trimEnd().length + step.ghostSql.length + 2))
                                }
                                vm.tutorialNext()
                            })
                            InkChip(if (ui.tutorialStep + 1 < tutorial.steps.size) "NEXT" else "GOT IT", { vm.tutorialNext() })
                        }
                    }
                    Tape(Modifier.align(Alignment.TopEnd).offset(x = (-18).dp, y = (-9).dp), seed = 3)
                }
            }
            Spacer(Modifier.height(10.dp))
        }

        // ---- query tabs ----
        Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), verticalAlignment = Alignment.Bottom) {
            tabs.forEachIndexed { i, t ->
                val sel = t.id == tab?.id
                Row(Modifier.padding(end = 4.dp).background(if (sel) c.paper else c.deskEdge).border(2.dp, c.border).clickable { vm.selectTab(i) }
                    .padding(horizontal = 10.dp, vertical = if (sel) 7.dp else 5.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text(t.title, fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 11.sp, color = if (sel) c.ink else c.inkSoft)
                    if (sel && tabs.size > 1) Text("  ×", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 13.sp, color = c.crimson, modifier = Modifier.clickable { vm.closeTab(t) })
                }
            }
            if (tabs.size < 6) Text("+", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 16.sp, color = c.ink,
                modifier = Modifier.border(2.dp, c.border).background(c.deskEdge).clickable { vm.addTab() }.padding(horizontal = 10.dp, vertical = 3.dp))
            if (ui.inTransaction) Highlighted("TXN OPEN", Modifier.padding(start = 8.dp, bottom = 6.dp), color = c.crimson)
        }
        // ---- editor ----
        Column(Modifier.fillMaxWidth().padding(end = 4.dp, bottom = 4.dp).paper(c.paper, c.border, c.shadow, 4.dp)) {
            SqlEditor(text, { text = it }, ghost = step?.ghostSql.orEmpty(), minLines = if (embedded || ui.outcome != null) 3 else 4, maxHeight = if (embedded) 110 else 150)
            Box(Modifier.fillMaxWidth().height(1.5.dp).background(c.border))
            SqlAccessoryBar({ text = text.insert(it) }, circled = step?.circle.orEmpty(), writeMode = m.writeMode)
            Box(Modifier.fillMaxWidth().height(1.5.dp).background(c.border))
            Row(Modifier.fillMaxWidth().padding(8.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                IconChip(R.drawable.ic_schema, "SCHEMA", step?.circle == "SCHEMA") { showSchema = true }
                IconChip(R.drawable.ic_manual, "HELP", false) { showHelp = true }
                Text("CLEAR", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 0.8.sp, color = c.inkSoft, modifier = Modifier.clickable { text = TextFieldValue("") }.padding(6.dp))
                Spacer(Modifier.weight(1f))
                InkButton(if (ui.running) "RUNNING…" else "▶  RUN", {
                    keyboard?.hide()
                    goalOpen = false // results take the freed space; tap the goal slip to reopen
                    tab?.let { vm.saveSql(it.id, text.text) }
                    vm.run(text.text)
                }, enabled = !ui.running && text.text.isNotBlank(), fill = if (step?.circle == "RUN") c.crimson else c.highlight,
                    content = if (step?.circle == "RUN") androidx.compose.ui.graphics.Color.White else c.onHighlight)
            }
        }
        Spacer(Modifier.height(8.dp))

        // ---- results ----
        val out = ui.outcome
        if (typing) Spacer(Modifier.weight(1f)) else Column(Modifier.fillMaxWidth().weight(1f).heightIn(min = 120.dp).padding(end = 4.dp, bottom = 4.dp).paper(c.paper, c.border, c.shadow, 4.dp)) {
            if (out == null) {
                Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                    Text("Run a query. Results land here.", fontFamily = JetBrainsMono, fontSize = 12.sp, color = c.inkSoft)
                }
            } else if (!out.ok) {
                Column(Modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(12.dp)) {
                    Highlighted(out.block.name.replace('_', ' '), color = c.crimson, style = androidx.compose.ui.text.TextStyle(fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 1.sp, color = androidx.compose.ui.graphics.Color.White))
                    Text(out.error.orEmpty(), fontFamily = JetBrainsMono, fontSize = 12.sp, lineHeight = 18.sp, color = c.crimson, modifier = Modifier.padding(top = 8.dp))
                }
            } else {
                Row(Modifier.fillMaxWidth().padding(start = 8.dp, end = 8.dp, top = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                    ModeChip(ResultMode.TABLE, R.drawable.ic_table, ui.mode, vm)
                    ModeChip(ResultMode.BAR, R.drawable.ic_bar, ui.mode, vm)
                    ModeChip(ResultMode.LINE, R.drawable.ic_line, ui.mode, vm)
                    ModeChip(ResultMode.PIE, R.drawable.ic_pie, ui.mode, vm)
                    ModeChip(ResultMode.KPI, R.drawable.ic_kpi, ui.mode, vm)
                    Spacer(Modifier.weight(1f))
                    Column(horizontalAlignment = Alignment.End) {
                        Text("${out.totalRows} row${if (out.totalRows == 1) "" else "s"}", fontFamily = JetBrainsMono, fontWeight = FontWeight.SemiBold, fontSize = 11.sp, color = c.ink)
                        Text("${out.elapsedMs} ms" + if (out.totalRows > out.rows.size) " · top ${out.rows.size}" else "", fontFamily = JetBrainsMono, fontSize = 9.sp, color = c.inkSoft)
                    }
                }
                if (out.message.isNotBlank()) Text(out.message, fontFamily = JetBrainsMono, fontSize = 11.sp, color = c.green, modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp))
                if (ui.mode != ResultMode.TABLE && out.columns.size > 0) {
                    Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 8.dp, vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
                        AxisPicker("X", out.columns, ui.xCol) { vm.setAxes(it, ui.yCol) }
                        Spacer(Modifier.width(10.dp))
                        AxisPicker("Y", out.columns, ui.yCol) { vm.setAxes(ui.xCol, it) }
                    }
                }
                Box(Modifier.fillMaxWidth().weight(1f).padding(top = 6.dp)) {
                    val series = remember(out, ui.xCol, ui.yCol) { seriesOf(out.rows, ui.xCol, ui.yCol) }
                    when (ui.mode) {
                        ResultMode.TABLE -> if (out.columns.isEmpty()) Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                            Text("Statement executed.", fontFamily = JetBrainsMono, fontSize = 12.sp, color = c.inkSoft)
                        } else ResultGrid(out.columns, out.rows, Modifier.fillMaxSize(), ui.highlightedRows, onRowTap = { vm.toggleRow(it) },
                            onCellCopy = { clipboard.setText(AnnotatedString(it)); vm.toast("Copied: $it", true) })
                        ResultMode.KPI -> KpiSummary(out.columns.getOrElse(ui.yCol) { "result" }, series, out.totalRows, Modifier.fillMaxSize())
                        else -> ResultChart(ui.mode.name, series, Modifier.fillMaxSize().padding(6.dp))
                    }
                }
                Box(Modifier.fillMaxWidth().height(1.5.dp).background(c.border))
                Row(Modifier.fillMaxWidth().padding(8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    InkButton(if (ui.highlightedRows.isEmpty()) "PIN TO BOARD" else "PIN ${ui.highlightedRows.size} ROW${if (ui.highlightedRows.size == 1) "" else "S"}", { vm.pinResult() },
                        fill = c.paper, content = c.ink, compact = true, enabled = out.columns.isNotEmpty())
                    Spacer(Modifier.weight(1f))
                    if (cp == null && m.finale != null) InkButton("KILL SWITCH", { vm.killSwitch() }, fill = c.crimson, content = androidx.compose.ui.graphics.Color.White, compact = true)
                    else InkButton("VERIFY CHECKPOINT", { vm.verify() }, compact = true)
                }
            }
        }
        Spacer(Modifier.height(6.dp))
    }
    if (showSchema) SchemaDrawer(m, done, { showSchema = false }) { text = text.insert(it) }
    if (showHelp) SqlHelpSheet { showHelp = false }
}

@Composable
private fun IconChip(icon: Int, label: String, circled: Boolean, onClick: () -> Unit) {
    val c = Desk.colors
    Row(Modifier.background(if (circled) c.highlight else c.paper).border(1.5.dp, if (circled) c.crimson else c.border).clickable(onClick = onClick).padding(horizontal = 8.dp, vertical = 6.dp), verticalAlignment = Alignment.CenterVertically) {
        Icon(painterResource(icon), null, tint = if (circled) c.onHighlight else c.ink, modifier = Modifier.size(16.dp))
        Text(label, fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 0.8.sp, color = if (circled) c.onHighlight else c.ink, modifier = Modifier.padding(start = 5.dp))
    }
}

@Composable
private fun ModeChip(mode: ResultMode, icon: Int, current: ResultMode, vm: GameViewModel) {
    val c = Desk.colors
    val sel = mode == current
    Box(Modifier.padding(end = 4.dp).background(if (sel) c.highlight else c.paper).border(1.5.dp, c.border).clickable { vm.setMode(mode) }.padding(6.dp)) {
        Icon(painterResource(icon), mode.name, tint = if (sel) c.onHighlight else c.ink, modifier = Modifier.size(18.dp))
    }
}

@Composable
private fun AxisPicker(label: String, columns: List<String>, selected: Int, onPick: (Int) -> Unit) {
    val c = Desk.colors
    Text("$label ", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, color = c.inkSoft)
    columns.forEachIndexed { i, name ->
        val sel = i == selected
        Text(name, fontFamily = JetBrainsMono, fontSize = 10.sp, color = if (sel) c.onHighlight else c.ink, maxLines = 1,
            modifier = Modifier.padding(end = 3.dp).background(if (sel) c.highlight else c.paper).border(1.dp, c.border).clickable { onPick(i) }.padding(horizontal = 6.dp, vertical = 3.dp))
    }
}

/** Schema drawer: tap a table or column to insert it. Locked tables show the clearance they need. */
@OptIn(ExperimentalMaterial3Api::class, ExperimentalLayoutApi::class)
@Composable
fun SchemaDrawer(m: CaseManifest, completed: Set<String>, onDismiss: () -> Unit, onInsert: (String) -> Unit) {
    val c = Desk.colors
    val open = m.unlockedTables(completed)
    ModalBottomSheet(onDismissRequest = onDismiss, containerColor = c.paper, shape = RectangleShape, dragHandle = null) {
        Column(Modifier.fillMaxWidth().heightIn(max = 520.dp).verticalScroll(rememberScrollState()).padding(16.dp)) {
            Text("Schema", fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = 24.sp, color = c.ink)
            Text("Tap a table or column to insert it at the cursor.", fontFamily = JetBrainsMono, fontSize = 11.sp, color = c.inkSoft, modifier = Modifier.padding(bottom = 10.dp))
            m.tables.forEach { t ->
                val revoked = t.name in m.revokedTables
                val unlocked = t.name in open
                Column(Modifier.fillMaxWidth().padding(bottom = 10.dp).border(1.5.dp, if (unlocked) c.border else c.inkSoft).padding(10.dp)) {
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Icon(painterResource(if (unlocked) R.drawable.ic_table else R.drawable.ic_lock), null, tint = if (unlocked) c.ink else c.inkSoft, modifier = Modifier.size(16.dp))
                        Text(t.name, fontFamily = JetBrainsMono, fontWeight = FontWeight.SemiBold, fontSize = 14.sp, color = if (unlocked) c.ink else c.inkSoft,
                            modifier = Modifier.padding(start = 6.dp).weight(1f).clickable(enabled = unlocked) { onInsert(t.name) })
                        Text(if (revoked) "REVOKED" else t.clearance.replace('_', ' '), fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 9.sp, letterSpacing = 0.8.sp,
                            color = if (revoked) c.crimson else c.inkSoft)
                        Text("  ${t.rows} rows", fontFamily = JetBrainsMono, fontSize = 10.sp, color = c.inkSoft)
                    }
                    if (t.note.isNotBlank()) Text(t.note, fontFamily = JetBrainsMono, fontSize = 10.sp, lineHeight = 14.sp, color = c.inkSoft, modifier = Modifier.padding(top = 3.dp))
                    if (unlocked) {
                        FlowRow(Modifier.padding(top = 6.dp), horizontalArrangement = Arrangement.spacedBy(5.dp), verticalArrangement = Arrangement.spacedBy(5.dp)) {
                            t.columns.forEach { col ->
                                Row(Modifier.background(c.deskEdge.copy(alpha = 0.5f)).clickable { onInsert(col.name) }.padding(horizontal = 6.dp, vertical = 4.dp)) {
                                    Text(col.name, fontFamily = JetBrainsMono, fontSize = 11.sp, color = c.ink)
                                    Text(" ${col.type.lowercase()}", fontFamily = JetBrainsMono, fontSize = 9.sp, color = c.inkSoft)
                                }
                            }
                        }
                    } else if (!revoked) {
                        Text("Locked. Verify the next checkpoint to raise your clearance.", fontFamily = JetBrainsMono, fontSize = 10.sp, color = c.crimson, modifier = Modifier.padding(top = 4.dp))
                    }
                }
            }
            Spacer(Modifier.height(24.dp))
        }
    }
}

private val HELP = listOf(
    "SELECT · FROM" to "SELECT job_id, gpu_pct\nFROM gpu_jobs",
    "WHERE" to "WHERE status = 'IDLE'\n  AND gpu_pct > 90",
    "ORDER BY · LIMIT" to "ORDER BY gpu_pct DESC\nLIMIT 5",
    "DISTINCT" to "SELECT DISTINCT owner_id FROM gpu_jobs",
    "JOIN" to "SELECT j.job_id, e.full_name\nFROM gpu_jobs j\nJOIN employees e ON e.employee_id = j.owner_id",
    "LEFT JOIN (find missing)" to "FROM a LEFT JOIN b ON b.id = a.id\nWHERE b.id IS NULL",
    "GROUP BY · HAVING" to "SELECT agent, COUNT(*) AS n, SUM(pct) AS total\nFROM slices\nGROUP BY agent\nHAVING COUNT(*) > 100",
    "LIKE · LENGTH" to "WHERE note LIKE '%==' AND LENGTH(note) > 40",
    "Subquery" to "WHERE id IN (SELECT id FROM other WHERE flag = 1)",
    "WITH (CTE)" to "WITH recent AS (\n  SELECT * FROM logs WHERE ts > '2026-03-14'\n)\nSELECT actor, COUNT(*) FROM recent GROUP BY actor",
    "UNION" to "SELECT actor, ts FROM a\nUNION ALL\nSELECT actor, ts FROM b",
    "LAG() · LEAD()" to "SELECT log_id,\n  log_id - LAG(log_id) OVER (ORDER BY log_id) AS gap\nFROM audit_logs",
    "NOT EXISTS" to "WHERE NOT EXISTS (\n  SELECT 1 FROM b WHERE b.id = a.id\n)",
    "WITH RECURSIVE" to "WITH RECURSIVE tree AS (\n  SELECT pid, parent_pid FROM procs WHERE pid = 214\n  UNION ALL\n  SELECT p.pid, p.parent_pid FROM procs p\n  JOIN tree t ON p.parent_pid = t.pid\n)\nSELECT * FROM tree",
    "Transactions (Act 4)" to "BEGIN TRANSACTION;\nUPDATE agents SET status = 'QUARANTINED'\nWHERE root_pid = 214;\nCOMMIT;   -- or ROLLBACK;",
    "Stay quiet" to "-- Broad scans raise NOISE.\n-- Name columns, add WHERE or LIMIT.\nEXPLAIN QUERY PLAN SELECT ...",
)

/** SQL Help: the field manual. */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SqlHelpSheet(onDismiss: () -> Unit) {
    val c = Desk.colors
    ModalBottomSheet(onDismissRequest = onDismiss, containerColor = c.paper, shape = RectangleShape, dragHandle = null) {
        Column(Modifier.fillMaxWidth().heightIn(max = 560.dp).verticalScroll(rememberScrollState()).padding(16.dp)) {
            Text("SQL Field Manual", fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = 24.sp, color = c.ink)
            Text("Patterns, not answers. Table names here are examples.", fontFamily = JetBrainsMono, fontSize = 11.sp, color = c.inkSoft, modifier = Modifier.padding(bottom = 12.dp))
            HELP.forEach { (title, sql) ->
                Highlighted(title.uppercase())
                Text(SqlHighlighter.highlight(sql, c), fontFamily = JetBrainsMono, fontSize = 12.sp, lineHeight = 18.sp, color = c.ink,
                    modifier = Modifier.fillMaxWidth().padding(top = 5.dp, bottom = 14.dp).border(1.dp, c.inkSoft).padding(8.dp))
            }
            Spacer(Modifier.height(24.dp))
        }
    }
}
