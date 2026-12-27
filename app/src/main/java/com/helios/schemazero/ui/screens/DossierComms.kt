package com.helios.schemazero.ui.screens

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.helios.schemazero.GameViewModel
import com.helios.schemazero.data.CommsMessage
import com.helios.schemazero.ui.components.Highlighted
import com.helios.schemazero.ui.components.InkButton
import com.helios.schemazero.ui.components.Portrait
import com.helios.schemazero.ui.components.Tape
import com.helios.schemazero.ui.components.TornEdge
import com.helios.schemazero.ui.components.paper
import com.helios.schemazero.ui.components.speakerName
import com.helios.schemazero.ui.theme.Desk
import com.helios.schemazero.ui.theme.Inter
import com.helios.schemazero.ui.theme.JetBrainsMono
import com.helios.schemazero.ui.theme.Newsreader
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/** Dossier: case summary, auto-logged briefing facts, checkpoint log and clearances. */
@Composable
fun DossierScreen(vm: GameViewModel, modifier: Modifier = Modifier) {
    val ui by vm.ui.collectAsState()
    val progress by vm.progress.collectAsState()
    val m = ui.manifest ?: return
    val c = Desk.colors
    val done = progress?.completed ?: emptySet()
    Column(modifier.verticalScroll(rememberScrollState()).padding(14.dp)) {
        Box {
            Column(Modifier.fillMaxWidth().padding(end = 4.dp, bottom = 4.dp).paper(c.paper, c.border, c.shadow, 4.dp)) {
                Column(Modifier.padding(16.dp)) {
                    Text("CASE FILE  ·  INCIDENT %02d".format(m.number), fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 1.4.sp, color = c.crimson)
                    Text(m.title, fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = 30.sp, lineHeight = 33.sp, color = c.ink)
                    Highlighted(m.sqlBadge.uppercase(), Modifier.padding(top = 6.dp))
                    Text(com.helios.schemazero.ui.components.marked(m.dossier.summary, c.highlight, c.onHighlight), fontFamily = JetBrainsMono, fontSize = 12.sp, lineHeight = 18.sp, color = c.ink, modifier = Modifier.padding(top = 12.dp))

                    Section("BRIEFING FACTS")
                    m.dossier.facts.forEach {
                        Row(Modifier.padding(top = 5.dp)) {
                            Text("■ ", fontSize = 9.sp, color = c.highlight, modifier = Modifier.padding(top = 3.dp))
                            Text(it, fontFamily = JetBrainsMono, fontSize = 12.sp, lineHeight = 17.sp, color = c.ink)
                        }
                    }
                    Section("CHECKPOINTS")
                    m.checkpoints.forEachIndexed { i, cp ->
                        val ok = cp.id in done
                        val reachable = ok || m.checkpoints.take(i).all { it.id in done }
                        Row(Modifier.padding(top = 7.dp), verticalAlignment = Alignment.Top) {
                            Box(Modifier.size(18.dp).background(if (ok) c.highlight else Color.Transparent).border(1.5.dp, c.border), contentAlignment = Alignment.Center) {
                                if (ok) Text("✓", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 11.sp, color = c.onHighlight)
                            }
                            Column(Modifier.padding(start = 8.dp)) {
                                Text(if (reachable) cp.title else "█████████", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 13.sp, color = if (reachable) c.ink else c.inkSoft)
                                if (reachable) Text(cp.goal, fontFamily = JetBrainsMono, fontSize = 11.sp, lineHeight = 15.sp, color = c.inkSoft)
                            }
                        }
                    }
                    Section("CLEARANCE")
                    val open = m.unlockedTables(done)
                    m.tables.forEach { t ->
                        val state = if (t.name in m.revokedTables) "REVOKED" else if (t.name in open) "OPEN" else "LOCKED"
                        Row(Modifier.fillMaxWidth().padding(top = 4.dp)) {
                            Text(t.name, fontFamily = JetBrainsMono, fontSize = 12.sp, color = if (state == "OPEN") c.ink else c.inkSoft, modifier = Modifier.weight(1f))
                            Text(t.clearance.replace('_', ' ') + "  ", fontFamily = Inter, fontWeight = FontWeight.SemiBold, fontSize = 9.sp, color = c.inkSoft)
                            Text(state, fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 9.sp, letterSpacing = 0.8.sp, color = if (state == "OPEN") c.green else c.crimson)
                        }
                    }
                    Section("HYGIENE")
                    Text("queries run   ${progress?.queries ?: 0}\nhints used    ${progress?.hintsUsed ?: 0}\nsystem noise  ${progress?.noise ?: 0}%", fontFamily = JetBrainsMono, fontSize = 12.sp, lineHeight = 18.sp, color = c.ink, modifier = Modifier.padding(top = 4.dp))
                    Spacer(Modifier.height(14.dp))
                    InkButton("RESET CASE", { vm.resetMission() }, fill = c.paper, content = c.crimson, compact = true)
                }
                TornEdge(color = c.desk, top = true, seed = m.number)
            }
            Tape(Modifier.align(Alignment.TopCenter).offset(y = (-9).dp), width = 84.dp, seed = m.number)
        }
        Spacer(Modifier.height(20.dp))
    }
}

@Composable
private fun Section(title: String) {
    val c = Desk.colors
    Row(Modifier.padding(top = 18.dp), verticalAlignment = Alignment.CenterVertically) {
        Text(title, fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 1.4.sp, color = c.ink)
        Box(Modifier.padding(start = 8.dp).weight(1f).height(1.5.dp).background(c.border))
    }
}

/** Comms: the incident channel. Maya, Marcus and AURA react to what your queries surface. */
@Composable
fun CommsScreen(vm: GameViewModel, modifier: Modifier = Modifier) {
    val comms by vm.comms.collectAsState()
    val c = Desk.colors
    val state = rememberLazyListState()
    LaunchedEffect(comms.size) { if (comms.isNotEmpty()) state.animateScrollToItem(comms.size - 1) }
    Column(modifier) {
        Row(Modifier.fillMaxWidth().padding(horizontal = 14.dp, vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) {
            Text("#incident-war-room", fontFamily = JetBrainsMono, fontWeight = FontWeight.SemiBold, fontSize = 14.sp, color = c.ink, modifier = Modifier.weight(1f))
            Box(Modifier.size(8.dp).background(c.green))
            Text("  LIVE", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 9.sp, letterSpacing = 1.sp, color = c.inkSoft)
        }
        if (comms.isEmpty()) {
            Text("No traffic yet. The channel reacts to what you find.", fontFamily = JetBrainsMono, fontSize = 12.sp, color = c.inkSoft, modifier = Modifier.padding(14.dp))
        }
        LazyColumn(Modifier.weight(1f), state = state, contentPadding = androidx.compose.foundation.layout.PaddingValues(horizontal = 14.dp, vertical = 6.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)) {
            items(comms, key = { it.id }) { MessageSlip(it) }
        }
    }
}

private val clock = SimpleDateFormat("HH:mm", Locale.US)

@Composable
private fun MessageSlip(msg: CommsMessage) {
    val c = Desk.colors
    val corrupt = msg.portrait.contains("glitch") || msg.portrait.contains("rogue") || msg.sender.equals("leviathan", true)
    Row(verticalAlignment = Alignment.Top) {
        Portrait(msg.portrait, 44.dp)
        Column(Modifier.padding(start = 8.dp).weight(1f).padding(end = 3.dp, bottom = 3.dp)
            .paper(if (corrupt) Color(0xFF1B1B1F) else c.paper, if (corrupt) c.crimson else c.border, if (corrupt) c.crimson else c.shadow, 3.dp, 1.5.dp).padding(10.dp)) {
            Row {
                Text(speakerName(msg.sender).substringBefore("  ·"), fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 1.sp,
                    color = if (corrupt) c.crimson else if (msg.sender.equals("aura", true)) c.cyan else c.ink, modifier = Modifier.weight(1f))
                Text(clock.format(Date(msg.sentAt)), fontFamily = JetBrainsMono, fontSize = 9.sp, color = c.inkSoft)
            }
            Text(msg.message, fontFamily = JetBrainsMono, fontSize = 12.sp, lineHeight = 18.sp, color = if (corrupt) Color(0xFFECECEF) else c.ink, modifier = Modifier.padding(top = 4.dp))
        }
    }
}
