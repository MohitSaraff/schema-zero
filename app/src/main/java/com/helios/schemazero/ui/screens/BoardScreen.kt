package com.helios.schemazero.ui.screens

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.gestures.detectTransformGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.requiredSize
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.wrapContentSize
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.clipToBounds
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.TransformOrigin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.window.Dialog
import com.helios.schemazero.GameViewModel
import com.helios.schemazero.R
import com.helios.schemazero.data.BoardCard
import com.helios.schemazero.sandbox.Accusation
import com.helios.schemazero.ui.components.Highlighted
import com.helios.schemazero.ui.components.InkButton
import com.helios.schemazero.ui.components.InkChip
import com.helios.schemazero.ui.components.KpiSummary
import com.helios.schemazero.ui.components.ResultChart
import com.helios.schemazero.ui.components.ResultGrid
import com.helios.schemazero.ui.components.Tape
import com.helios.schemazero.ui.components.paper
import com.helios.schemazero.ui.components.seriesOf
import com.helios.schemazero.ui.theme.Desk
import com.helios.schemazero.ui.theme.Inter
import com.helios.schemazero.ui.theme.JetBrainsMono
import com.helios.schemazero.ui.theme.Newsreader
import kotlin.math.abs
import kotlin.random.Random

private const val CARD_W = 220f
private const val CARD_H = 190f
private val THREADS = mapOf("RED" to Color(0xFFC83E2B), "YELLOW" to Color(0xFFE0A800), "CYAN" to Color(0xFF2BA8B8), "GREEN" to Color(0xFF3A8C62))
private val NOTES = mapOf("YELLOW" to Color(0xFFFBE38A), "PINK" to Color(0xFFF6B8B0), "BLUE" to Color(0xFFB5E0E6), "GREEN" to Color(0xFFC4E3B5))

private enum class Tool { SELECT, THREAD }

/** Investigation Board: pan/zoom graph paper with pinned evidence, sticky notes and coloured threads. */
@Composable
fun BoardScreen(vm: GameViewModel, modifier: Modifier = Modifier) {
    val ui by vm.ui.collectAsState()
    val cards by vm.cards.collectAsState()
    val threads by vm.threads.collectAsState()
    val progress by vm.progress.collectAsState()
    val m = ui.manifest ?: return
    val c = Desk.colors
    val density = LocalDensity.current.density

    var scale by remember { mutableFloatStateOf(0.8f) }
    var pan by remember { mutableStateOf(Offset(20f, 20f)) }
    var viewport by remember { mutableStateOf(IntSize.Zero) }
    var tool by remember { mutableStateOf(Tool.SELECT) }
    var threadColor by remember { mutableStateOf("RED") }
    var threadFrom by remember { mutableStateOf<Long?>(null) }
    var selected by remember { mutableStateOf<Long?>(null) }
    var console by remember { mutableStateOf(false) }
    var noteDialog by remember { mutableStateOf<BoardCard?>(null) }
    var newNote by remember { mutableStateOf(false) }
    var accuse by remember { mutableStateOf(false) }
    val dragging = remember { mutableStateMapOf<Long, Offset>() }
    fun pos(card: BoardCard) = dragging[card.id] ?: Offset(card.x, card.y)

    fun fit() {
        if (cards.isEmpty() || viewport.width == 0) return
        val minX = cards.minOf { pos(it).x } - 20f
        val minY = cards.minOf { pos(it).y } - 30f
        val maxX = cards.maxOf { pos(it).x } + CARD_W + 20f
        val maxY = cards.maxOf { pos(it).y } + CARD_H + 20f
        val s = minOf(viewport.width / ((maxX - minX) * density), viewport.height / ((maxY - minY) * density)).coerceIn(0.3f, 1.4f)
        scale = s
        pan = Offset(-minX * density * s + (viewport.width - (maxX - minX) * density * s) / 2, -minY * density * s + 40f * density)
    }
    fun zoom(f: Float) {
        val centre = Offset(viewport.width / 2f, viewport.height / 2f)
        val ns = (scale * f).coerceIn(0.3f, 2.5f)
        pan = centre - (centre - pan) * (ns / scale)
        scale = ns
    }
    LaunchedEffect(viewport, cards.isNotEmpty()) { if (viewport.width > 0 && cards.isNotEmpty() && pan == Offset(20f, 20f)) fit() }

    Box(modifier.clipToBounds().onSizeChanged { viewport = it }) {
        // ---- canvas ----
        Box(Modifier.fillMaxSize().pointerInput(Unit) {
            detectTransformGestures { centroid, p, z, _ ->
                val ns = (scale * z).coerceIn(0.3f, 2.5f)
                pan = centroid - (centroid - pan) * (ns / scale) + p
                scale = ns
            }
        }.pointerInput(Unit) { detectTapGestures { selected = null; threadFrom = null } }) {
            Box(Modifier.wrapContentSize(Alignment.TopStart, unbounded = true).requiredSize(4000.dp)
                .graphicsLayer { scaleX = scale; scaleY = scale; translationX = pan.x; translationY = pan.y; transformOrigin = TransformOrigin(0f, 0f) }) {
                Canvas(Modifier.size(1.dp)) {
                    threads.forEach { t ->
                        val a = cards.firstOrNull { it.id == t.fromCard } ?: return@forEach
                        val b = cards.firstOrNull { it.id == t.toCard } ?: return@forEach
                        val p1 = Offset((pos(a).x + CARD_W / 2).dp.toPx(), pos(a).y.dp.toPx())
                        val p2 = Offset((pos(b).x + CARD_W / 2).dp.toPx(), pos(b).y.dp.toPx())
                        val sag = 26.dp.toPx() + abs(p2.x - p1.x) * 0.08f
                        val path = Path().apply {
                            moveTo(p1.x, p1.y)
                            quadraticTo((p1.x + p2.x) / 2, maxOf(p1.y, p2.y) + sag, p2.x, p2.y)
                        }
                        drawPath(path, Color(0x55000000), style = Stroke(4.dp.toPx(), cap = StrokeCap.Round))
                        drawPath(path, THREADS[t.color] ?: THREADS.getValue("RED"), style = Stroke(2.5.dp.toPx(), cap = StrokeCap.Round))
                    }
                }
                cards.forEach { card ->
                    val p = pos(card)
                    val current by rememberUpdatedState(card)
                    val currentTool by rememberUpdatedState(tool)
                    Box(Modifier.offset(p.x.dp, p.y.dp).width(CARD_W.dp)
                        .pointerInput(card.id) {
                            detectDragGestures(
                                onDragStart = { dragging[card.id] = Offset(current.x, current.y) },
                                onDragEnd = { dragging.remove(card.id)?.let { vm.moveCard(card.id, it.x, it.y) } },
                                onDragCancel = { dragging.remove(card.id) },
                            ) { change, drag ->
                                change.consume()
                                val now = dragging[card.id] ?: Offset(current.x, current.y)
                                dragging[card.id] = Offset((now.x + drag.x / density).coerceIn(0f, 3700f), (now.y + drag.y / density).coerceIn(0f, 3700f))
                            }
                        }
                        .pointerInput(card.id) {
                            detectTapGestures(onDoubleTap = { if (current.kind == "NOTE") noteDialog = current }) {
                                if (currentTool == Tool.THREAD) {
                                    val from = threadFrom
                                    if (from == null) threadFrom = card.id else {
                                        vm.addThread(from, card.id, threadColor)
                                        threadFrom = null
                                    }
                                } else selected = if (selected == card.id) null else card.id
                            }
                        }) {
                        EvidenceCard(vm, card, selected == card.id || threadFrom == card.id)
                        // push pin: the thread anchor
                        Box(Modifier.align(Alignment.TopCenter).offset(y = (-7).dp).size(14.dp).clip(CircleShape)
                            .background(if (threadFrom == card.id) c.highlight else c.crimson).border(1.5.dp, c.border, CircleShape))
                    }
                }
                // thread knots: tap in THREAD mode to cut
                if (tool == Tool.THREAD) threads.forEach { t ->
                    val a = cards.firstOrNull { it.id == t.fromCard } ?: return@forEach
                    val b = cards.firstOrNull { it.id == t.toCard } ?: return@forEach
                    val mx = (pos(a).x + pos(b).x) / 2 + CARD_W / 2
                    val sag = 26f + abs(pos(b).x - pos(a).x) * 0.08f
                    val my = (pos(a).y + pos(b).y) / 4 + (maxOf(pos(a).y, pos(b).y) + sag) / 2
                    Box(Modifier.offset((mx - 11).dp, (my - 11).dp).size(22.dp).clip(CircleShape).background(c.paper).border(1.5.dp, c.border, CircleShape)
                        .clickable { vm.deleteThread(t) }, contentAlignment = Alignment.Center) {
                        Text("✕", fontSize = 10.sp, fontWeight = FontWeight.Bold, color = c.crimson)
                    }
                }
            }
        }

        // ---- status strip ----
        Row(Modifier.align(Alignment.TopStart).padding(10.dp), verticalAlignment = Alignment.CenterVertically) {
            Highlighted("${cards.count { it.kind == "TABLE" || it.kind == "CHART" }} EVIDENCE  ·  ${threads.size} THREADS")
            if (tool == Tool.THREAD) Text(if (threadFrom == null) "  tap a card to start a thread" else "  now tap the card it connects to",
                fontFamily = JetBrainsMono, fontSize = 10.sp, color = c.crimson)
        }

        // ---- selected card actions ----
        val sel = cards.firstOrNull { it.id == selected }
        if (sel != null && tool == Tool.SELECT && sel.kind != "BRIEF") {
            Row(Modifier.align(Alignment.TopEnd).padding(10.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                if (sel.kind == "NOTE") InkChip("EDIT", { noteDialog = sel })
                InkChip("REMOVE", { vm.deleteCard(sel); selected = null })
            }
        }

        // ---- close case ----
        val allDone = m.checkpoints.all { it.id in (progress?.completed ?: emptySet()) }
        if (m.accusation != null && allDone && progress?.status != "SOLVED" && !console) {
            Box(Modifier.align(Alignment.BottomCenter).padding(bottom = 74.dp)) { InkButton("CLOSE THE CASE", { accuse = true }, fill = c.crimson, content = Color.White) }
        }

        // ---- dock ----
        if (!console) Column(Modifier.align(Alignment.BottomCenter).padding(10.dp), horizontalAlignment = Alignment.CenterHorizontally) {
            if (tool == Tool.THREAD) Row(Modifier.padding(bottom = 6.dp).background(c.paper).border(1.5.dp, c.border).padding(6.dp), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                THREADS.forEach { (name, col) ->
                    Box(Modifier.size(22.dp).clip(CircleShape).background(col).border(if (threadColor == name) 3.dp else 1.dp, c.border, CircleShape).clickable { threadColor = name })
                }
            }
            Row(Modifier.padding(end = 4.dp, bottom = 4.dp).paper(c.paper, c.border, c.shadow, 4.dp).padding(4.dp)) {
                DockItem(R.drawable.ic_select, "SELECT", tool == Tool.SELECT) { tool = Tool.SELECT; threadFrom = null }
                DockItem(R.drawable.ic_thread, "THREAD", tool == Tool.THREAD) { tool = Tool.THREAD; selected = null }
                DockItem(R.drawable.ic_zoom, "ZOOM", false) { zoom(if (scale >= 1.6f) 0.4f else 1.35f) }
                DockItem(R.drawable.ic_fit, "FIT", false) { fit() }
                DockItem(R.drawable.ic_query, "CONSOLE", false) { console = true }
                DockItem(R.drawable.ic_note, "ADD", false) { newNote = true }
            }
        }

        // ---- slide-over SQL console ----
        AnimatedVisibility(console, Modifier.align(Alignment.BottomCenter), enter = slideInVertically { it }, exit = slideOutVertically { it }) {
            Column(Modifier.fillMaxWidth().fillMaxHeight(0.78f).background(c.desk).border(2.dp, c.border)) {
                Row(Modifier.fillMaxWidth().background(c.ink).clickable { console = false }.padding(horizontal = 12.dp, vertical = 8.dp)) {
                    Text("SQL CONSOLE", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 11.sp, letterSpacing = 1.2.sp, color = c.paper, modifier = Modifier.weight(1f))
                    Text("CLOSE ▾", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 11.sp, color = c.highlight)
                }
                QueryDesk(vm, Modifier.fillMaxSize(), embedded = true)
            }
        }
    }

    if (newNote || noteDialog != null) {
        val editing = noteDialog
        NoteDialog(editing?.payload.orEmpty(), editing?.color ?: "YELLOW", onDismiss = { newNote = false; noteDialog = null }) { text, color ->
            if (editing != null) vm.editNote(editing.copy(color = color), text) else {
                val centre = (Offset(viewport.width / 2f, viewport.height / 2f) - pan) / (scale * density)
                vm.addNote(text, (centre.x - CARD_W / 2).coerceIn(0f, 3700f), (centre.y - 60f).coerceIn(0f, 3700f), color)
            }
            newNote = false; noteDialog = null
        }
    }
    val acc = m.accusation
    if (accuse && acc != null) AccuseDialog(acc, m.number, { accuse = false }) { accuse = false; vm.accuse(it) }
}

@Composable
private fun DockItem(icon: Int, label: String, selected: Boolean, onClick: () -> Unit) {
    val c = Desk.colors
    Column(Modifier.background(if (selected) c.highlight else Color.Transparent).clickable(onClick = onClick).padding(horizontal = 9.dp, vertical = 6.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Icon(painterResource(icon), label, tint = if (selected) c.onHighlight else c.ink, modifier = Modifier.size(20.dp))
        Text(label, fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 8.sp, letterSpacing = 0.6.sp, color = if (selected) c.onHighlight else c.ink, modifier = Modifier.padding(top = 2.dp))
    }
}

@Composable
private fun EvidenceCard(vm: GameViewModel, card: BoardCard, active: Boolean) {
    val c = Desk.colors
    val tilt = remember(card.id) { Random(card.id).nextFloat() * 3f - 1.5f }
    val outline = if (active) c.crimson else c.border
    when (card.kind) {
        "NOTE" -> Column(Modifier.rotate(tilt).fillMaxWidth().padding(end = 3.dp, bottom = 3.dp)
            .drawBehind { drawRect(Color(0x40000000), Offset(3.dp.toPx(), 3.dp.toPx()), size) }
            .background(NOTES[card.color] ?: NOTES.getValue("YELLOW")).border(if (active) 2.dp else 0.dp, if (active) c.crimson else Color.Transparent).padding(12.dp)) {
            Text(card.payload, fontFamily = Newsreader, fontWeight = FontWeight.Medium, fontSize = 15.sp, lineHeight = 19.sp, color = Color(0xFF18181B), maxLines = 8, overflow = TextOverflow.Ellipsis)
        }
        "BRIEF" -> Box(Modifier.rotate(tilt)) {
            Column(Modifier.fillMaxWidth().padding(end = 4.dp, bottom = 4.dp).paper(c.paper, outline, c.shadow, 4.dp).padding(12.dp)) {
                Text("PINNED BRIEFING", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 8.sp, letterSpacing = 1.2.sp, color = c.crimson)
                Text(card.title, fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = 19.sp, lineHeight = 22.sp, color = c.ink)
                Text(com.helios.schemazero.ui.components.marked(card.payload, c.highlight, c.onHighlight), fontFamily = JetBrainsMono, fontSize = 9.sp, lineHeight = 13.sp, color = c.ink, maxLines = 9, overflow = TextOverflow.Ellipsis, modifier = Modifier.padding(top = 6.dp))
            }
            Tape(Modifier.align(Alignment.TopStart).offset(x = 8.dp, y = (-8).dp), width = 46.dp, height = 16.dp, seed = 2)
        }
        else -> {
            val snap = remember(card.payload) { vm.snapshot(card) }
            Column(Modifier.rotate(tilt).fillMaxWidth().padding(end = 4.dp, bottom = 4.dp).paper(c.paper, outline, c.shadow, 4.dp)) {
                Row(Modifier.fillMaxWidth().background(c.ink).padding(horizontal = 8.dp, vertical = 5.dp)) {
                    Text(card.title, fontFamily = JetBrainsMono, fontWeight = FontWeight.SemiBold, fontSize = 10.sp, color = c.paper, maxLines = 1, overflow = TextOverflow.Ellipsis, modifier = Modifier.weight(1f))
                    Text(if (card.kind == "CHART") snap?.mode.orEmpty() else "${snap?.totalRows ?: 0} rows", fontFamily = JetBrainsMono, fontSize = 9.sp, color = c.highlight)
                }
                if (snap == null) Text("unreadable snapshot", fontFamily = JetBrainsMono, fontSize = 10.sp, color = c.crimson, modifier = Modifier.padding(8.dp))
                else if (card.kind == "CHART") {
                    val series = remember(snap) { seriesOf(snap.rows, snap.xCol, snap.yCol) }
                    if (snap.mode == "KPI") KpiSummary(snap.columns.getOrElse(snap.yCol) { "result" }, series, snap.totalRows, Modifier.fillMaxWidth().height(96.dp), compact = true)
                    else ResultChart(snap.mode, series, Modifier.fillMaxWidth().height(110.dp).padding(6.dp), compact = true)
                } else {
                    Box(Modifier.height((26 + snap.rows.take(6).size * 19).dp).clipToBounds()) { ResultGrid(snap.columns, snap.rows.take(6), compact = true) }
                    if (snap.rows.size > 6) Text("+${snap.rows.size - 6} more pinned", fontFamily = JetBrainsMono, fontSize = 8.sp, color = c.inkSoft, modifier = Modifier.padding(horizontal = 8.dp))
                }
                Text(snap?.sql.orEmpty().replace(Regex("\\s+"), " "), fontFamily = JetBrainsMono, fontSize = 8.sp, lineHeight = 11.sp, color = c.inkSoft, maxLines = 2, overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.padding(horizontal = 8.dp, vertical = 5.dp))
            }
        }
    }
}

@Composable
private fun NoteDialog(initial: String, initialColor: String, onDismiss: () -> Unit, onSave: (String, String) -> Unit) {
    val c = Desk.colors
    var text by remember { mutableStateOf(initial) }
    var color by remember { mutableStateOf(initialColor) }
    Dialog(onDismissRequest = onDismiss) {
        Column(Modifier.fillMaxWidth().padding(end = 4.dp, bottom = 4.dp).paper(NOTES[color] ?: NOTES.getValue("YELLOW"), c.border, c.shadow, 4.dp).padding(14.dp)) {
            Text("STICKY NOTE", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 1.2.sp, color = Color(0xFF18181B))
            Box(Modifier.padding(top = 8.dp).fillMaxWidth().height(120.dp)) {
                if (text.isEmpty()) Text("Write a theory…", fontFamily = Newsreader, fontSize = 17.sp, color = Color(0x8018181B))
                BasicTextField(text, { if (it.length <= 240) text = it }, textStyle = TextStyle(fontFamily = Newsreader, fontWeight = FontWeight.Medium, fontSize = 17.sp, lineHeight = 22.sp, color = Color(0xFF18181B)),
                    cursorBrush = SolidColor(Color(0xFFC83E2B)), modifier = Modifier.fillMaxSize())
            }
            Row(Modifier.padding(top = 8.dp), horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                NOTES.forEach { (name, col) ->
                    Box(Modifier.size(22.dp).background(col).border(if (color == name) 3.dp else 1.dp, Color(0xFF18181B)).clickable { color = name })
                }
                Spacer(Modifier.weight(1f))
                InkButton("PIN", { if (text.isNotBlank()) onSave(text.trim(), color) }, compact = true, enabled = text.isNotBlank(), fill = Color(0xFF18181B), content = Color.White)
            }
        }
    }
}

@Composable
private fun AccuseDialog(acc: Accusation, seed: Int, onDismiss: () -> Unit, onPick: (String) -> Unit) {
    val c = Desk.colors
    val options = remember(acc) { (acc.decoys + acc.culprit).shuffled(Random(seed * 31)) }
    Dialog(onDismissRequest = onDismiss) {
        Column(Modifier.fillMaxWidth().padding(end = 4.dp, bottom = 4.dp).paper(c.paper, c.border, c.shadow, 4.dp).padding(16.dp)) {
            Text("CLOSE THE CASE", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 1.4.sp, color = c.crimson)
            Text(acc.prompt, fontFamily = Newsreader, fontWeight = FontWeight.SemiBold, fontSize = 20.sp, lineHeight = 24.sp, color = c.ink, modifier = Modifier.padding(top = 4.dp, bottom = 4.dp))
            Text("Your pinned evidence must name the culprit." + if (acc.requiredThreads > 0) " ${acc.requiredThreads} threads must connect it." else "",
                fontFamily = JetBrainsMono, fontSize = 11.sp, lineHeight = 15.sp, color = c.inkSoft, modifier = Modifier.padding(bottom = 10.dp))
            options.forEach { o ->
                Text(o, fontFamily = JetBrainsMono, fontWeight = FontWeight.SemiBold, fontSize = 14.sp, color = c.ink,
                    modifier = Modifier.fillMaxWidth().padding(bottom = 8.dp).border(1.5.dp, c.border).clickable { onPick(o) }.padding(12.dp))
            }
        }
    }
}
