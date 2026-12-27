package com.helios.schemazero.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.helios.schemazero.GameViewModel
import com.helios.schemazero.media.Sfx
import com.helios.schemazero.sandbox.BriefingBeat
import com.helios.schemazero.sandbox.BriefingDiagram
import com.helios.schemazero.ui.components.DeskBackground
import com.helios.schemazero.ui.components.Highlighted
import com.helios.schemazero.ui.components.InkButton
import com.helios.schemazero.ui.components.Portrait
import com.helios.schemazero.ui.components.ResultGrid
import com.helios.schemazero.ui.components.SqlHighlighter
import com.helios.schemazero.ui.components.Tape
import com.helios.schemazero.ui.components.TornEdge
import com.helios.schemazero.ui.components.paper
import com.helios.schemazero.ui.components.speakerName
import com.helios.schemazero.ui.theme.Desk
import com.helios.schemazero.ui.theme.Inter
import com.helios.schemazero.ui.theme.JetBrainsMono
import com.helios.schemazero.ui.theme.Newsreader
import kotlinx.coroutines.delay

/** Chapter intro: a scrapbook briefing revealed beat by beat with typewriter dialogue. */
@Composable
fun BriefingScreen(vm: GameViewModel) {
    val ui by vm.ui.collectAsState()
    val m = ui.manifest ?: return
    val c = Desk.colors
    val beats = m.briefing.beats
    var shown by remember(m.id) { mutableIntStateOf(1) }
    var typed by remember(m.id) { mutableIntStateOf(0) }
    val scroll = rememberScrollState()
    val current = beats.getOrNull(shown - 1)
    val typing = current != null && typed < current.text.length

    LaunchedEffect(shown) {
        val beat = beats.getOrNull(shown - 1) ?: return@LaunchedEffect
        typed = 0
        while (typed < beat.text.length) {
            delay(22)
            typed = (typed + 2).coerceAtMost(beat.text.length)
            if (typed % 6 == 0) vm.audio.play(Sfx.TYPEWRITER_TICK, 0.35f)
        }
    }
    LaunchedEffect(shown, typed) { scroll.animateScrollTo(scroll.maxValue) }

    fun advance() {
        val beat = current ?: return
        if (typing) typed = beat.text.length else if (shown < beats.size) shown++
    }

    DeskBackground {
        Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding()
            .clickable(remember { MutableInteractionSource() }, null) { advance() }) {
            Column(Modifier.weight(1f).verticalScroll(scroll).padding(horizontal = 16.dp)) {
                Spacer(Modifier.height(16.dp))
                Text(m.briefing.stamp, fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 1.4.sp, color = c.crimson)
                Text(m.title, fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = 38.sp, lineHeight = 40.sp, color = c.ink, modifier = Modifier.padding(top = 4.dp))
                Row(Modifier.padding(top = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                    Highlighted("INCIDENT %02d".format(m.number))
                    Text("  " + m.briefing.subtitle, fontFamily = Inter, fontWeight = FontWeight.SemiBold, fontSize = 10.sp, letterSpacing = 1.sp, color = c.inkSoft)
                }
                Text(m.hook, fontFamily = Newsreader, fontWeight = FontWeight.Medium, fontSize = 17.sp, lineHeight = 23.sp, color = c.ink, modifier = Modifier.padding(top = 12.dp, bottom = 16.dp))
                beats.take(shown).forEachIndexed { i, beat ->
                    val last = i == shown - 1
                    BeatCard(beat, if (last) beat.text.take(typed) else beat.text, i)
                    if (beat.diagram != null && (!last || !typing)) DiagramCard(beat.diagram, i)
                    Spacer(Modifier.height(14.dp))
                }
                Spacer(Modifier.height(20.dp))
            }
            Row(Modifier.fillMaxWidth().background(c.paper).border(2.dp, c.border).padding(horizontal = 14.dp, vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) {
                Text("${shown.coerceAtMost(beats.size)}/${beats.size}", fontFamily = JetBrainsMono, fontSize = 11.sp, color = c.inkSoft)
                Text("  SKIP", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 1.sp, color = c.inkSoft,
                    modifier = Modifier.clickable { vm.briefingDone() }.padding(8.dp))
                Spacer(Modifier.weight(1f))
                if (shown >= beats.size && !typing) InkButton("OPEN QUERY DESK  →", { vm.briefingDone() })
                else InkButton(if (typing) "…" else "NEXT  ▸", { advance() }, fill = c.paper, content = c.ink)
            }
        }
    }
}

@Composable
private fun BeatCard(beat: BriefingBeat, text: String, index: Int) {
    val c = Desk.colors
    Row(verticalAlignment = Alignment.Top) {
        Portrait(beat.portrait, 64.dp, Modifier.rotate(if (index % 2 == 0) -2f else 2f))
        Column(Modifier.padding(start = 10.dp).weight(1f).padding(end = 3.dp, bottom = 3.dp).paper(c.paper, c.border, c.shadow, 3.dp).padding(10.dp)) {
            Text(speakerName(beat.speaker), fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 9.sp, letterSpacing = 1.sp,
                color = if (beat.speaker.equals("aura", true)) c.cyan else c.crimson)
            Box(Modifier.padding(top = 5.dp)) {
                // Reserve the final height so the card does not jump while typing.
                Text(beat.text, fontFamily = JetBrainsMono, fontSize = 13.sp, lineHeight = 19.sp, color = androidx.compose.ui.graphics.Color.Transparent)
                Text(text, fontFamily = JetBrainsMono, fontSize = 13.sp, lineHeight = 19.sp, color = c.ink)
            }
        }
    }
}

/** A taped diagram: the SQL idea of the mission shown on a tiny highlighted table. */
@Composable
private fun DiagramCard(d: BriefingDiagram, index: Int) {
    val c = Desk.colors
    Box(Modifier.padding(top = 14.dp, start = 10.dp, end = 6.dp).rotate(if (index % 2 == 0) 0.8f else -0.8f)) {
        Column(Modifier.fillMaxWidth().padding(end = 4.dp, bottom = 4.dp).paper(c.paperAlt, c.border, c.shadow, 4.dp)) {
            Column(Modifier.padding(12.dp)) {
                Text(d.note, fontFamily = Newsreader, fontWeight = FontWeight.SemiBold, fontSize = 16.sp, lineHeight = 20.sp, color = c.ink)
                Text(SqlHighlighter.highlight(d.sql, c), fontFamily = JetBrainsMono, fontSize = 12.sp, lineHeight = 18.sp, color = c.ink, modifier = Modifier.padding(top = 8.dp))
                Box(Modifier.padding(top = 10.dp).border(1.5.dp, c.border)) {
                    ResultGrid(d.columns, d.rows, highlighted = if (d.highlightRow >= 0) setOf(d.highlightRow) else emptySet(), compact = true)
                }
                if (d.caption.isNotBlank()) Text("↑ " + d.caption, fontFamily = JetBrainsMono, fontWeight = FontWeight.SemiBold, fontSize = 11.sp, lineHeight = 15.sp, color = c.crimson, modifier = Modifier.padding(top = 6.dp))
            }
            TornEdge(color = c.desk, top = true, seed = index + 11)
        }
        Tape(Modifier.align(Alignment.TopCenter).offset(y = (-10).dp), seed = index + 5, angle = if (index % 2 == 0) -4f else 5f)
    }
}
