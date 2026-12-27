package com.helios.schemazero.ui.screens

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.isImeVisible
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.helios.schemazero.GameViewModel
import com.helios.schemazero.R
import com.helios.schemazero.Screen
import com.helios.schemazero.data.MissionProgress
import com.helios.schemazero.media.Cutscenes
import com.helios.schemazero.sandbox.CaseManifest
import com.helios.schemazero.ui.components.DeskBackground
import com.helios.schemazero.ui.components.Highlighted
import com.helios.schemazero.ui.components.InkButton
import com.helios.schemazero.ui.components.InkChip
import com.helios.schemazero.ui.components.Portrait
import com.helios.schemazero.ui.components.ResultGrid
import com.helios.schemazero.ui.components.SqlAccessoryBar
import com.helios.schemazero.ui.components.SqlEditor
import com.helios.schemazero.ui.components.Tape
import com.helios.schemazero.ui.components.TornEdge
import com.helios.schemazero.ui.components.drawableId
import com.helios.schemazero.ui.components.insert
import com.helios.schemazero.ui.components.paper
import com.helios.schemazero.ui.theme.Desk
import com.helios.schemazero.ui.theme.Inter
import com.helios.schemazero.ui.theme.JetBrainsMono
import com.helios.schemazero.ui.theme.Newsreader
import kotlinx.coroutines.delay

private val ACTS = listOf("Ghost in the Logs", "Trace the Swarm", "The Hidden Schema", "Singularity at 90%")

@Composable
fun BootScreen(vm: GameViewModel) {
    val c = Desk.colors
    val a = remember { Animatable(0f) }
    LaunchedEffect(Unit) {
        a.animateTo(1f, tween(900))
        delay(900)
        vm.bootFinished()
    }
    DeskBackground {
        Column(Modifier.fillMaxSize().clickable { vm.bootFinished() }, horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
            Image(painterResource(R.drawable.crest_helios_ai), "Helios AI", Modifier.size(120.dp).alpha(a.value).scale(0.9f + 0.1f * a.value))
            Text("SCHEMA ZERO", fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = 44.sp, color = c.ink, modifier = Modifier.padding(top = 18.dp).alpha(a.value))
            Highlighted("A SQL DETECTIVE THRILLER", Modifier.padding(top = 6.dp).alpha(a.value))
            Text("helios-db-01  ·  night shift", fontFamily = JetBrainsMono, fontSize = 11.sp, color = c.inkSoft, modifier = Modifier.padding(top = 26.dp).alpha(a.value))
        }
    }
}

/** Home: the Operations Gazette masthead and the dossier shelf of act folders. */
@Composable
fun HomeScreen(vm: GameViewModel) {
    val c = Desk.colors
    val progress by vm.allProgress.collectAsState()
    val settings by vm.settings.collectAsState()
    val solved = vm.cases.manifests.count { progress[it.id]?.status == MissionProgress.STATUS_SOLVED }
    val next = vm.cases.manifests.firstOrNull { progress[it.id]?.status != MissionProgress.STATUS_SOLVED }
    DeskBackground {
        Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().verticalScroll(rememberScrollState()).padding(horizontal = 14.dp)) {
            Spacer(Modifier.height(12.dp))
            // masthead
            Column(Modifier.fillMaxWidth().padding(end = 4.dp, bottom = 4.dp).paper(c.paper, c.border, c.shadow, 4.dp)) {
                Column(Modifier.padding(horizontal = 14.dp, vertical = 12.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                    Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                        Text("VOL. XII  ·  NIGHT EDITION", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 8.sp, letterSpacing = 1.2.sp, color = c.inkSoft, modifier = Modifier.weight(1f))
                        Text("$solved / 12 CLOSED", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 8.sp, letterSpacing = 1.2.sp, color = c.crimson)
                    }
                    Box(Modifier.padding(vertical = 6.dp).fillMaxWidth().height(2.dp).background(c.border))
                    Text("The Operations Gazette", fontFamily = Newsreader, fontWeight = FontWeight.Bold, softWrap = false,
                        fontSize = if (androidx.compose.ui.platform.LocalConfiguration.current.screenWidthDp < 385) 26.sp else 31.sp, color = c.ink, textAlign = TextAlign.Center, maxLines = 1)
                    Text("Helios AI internal incident record", fontFamily = Newsreader, fontStyle = FontStyle.Italic, fontWeight = FontWeight.Medium, fontSize = 13.sp, color = c.inkSoft)
                    Box(Modifier.padding(top = 8.dp).fillMaxWidth().height(2.dp).background(c.border))
                    if (next != null) {
                        Row(Modifier.padding(top = 12.dp), verticalAlignment = Alignment.CenterVertically) {
                            Portrait(if (next.act >= 3) "portrait_maya_stressed" else "portrait_maya_alert", 58.dp)
                            Column(Modifier.padding(start = 10.dp).weight(1f)) {
                                Highlighted(if (progress[next.id] == null) "NEW INCIDENT" else "IN PROGRESS")
                                Text(next.title, fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = 22.sp, lineHeight = 24.sp, color = c.ink, modifier = Modifier.padding(top = 3.dp))
                                Text(next.hook, fontFamily = JetBrainsMono, fontSize = 10.sp, lineHeight = 14.sp, color = c.inkSoft, maxLines = 3)
                            }
                        }
                        InkButton(if (progress[next.id] == null) "OPEN CASE FILE  →" else "RESUME INVESTIGATION  →", { vm.openMission(next.id) }, Modifier.padding(top = 12.dp).fillMaxWidth())
                    } else {
                        Text("Every incident is closed. Replay any case to find the other endings.", fontFamily = JetBrainsMono, fontSize = 12.sp, lineHeight = 17.sp, color = c.ink, modifier = Modifier.padding(top = 12.dp))
                    }
                }
                TornEdge(color = c.desk, top = true, seed = 4)
            }
            // quick actions
            Row(Modifier.padding(top = 14.dp).fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                HomeTile(R.drawable.ic_daily, "DAILY BREACH", Modifier.weight(1f)) { vm.openDaily() }
                HomeTile(R.drawable.ic_archive, "ARCHIVES", Modifier.weight(1f)) { vm.go(Screen.Archives) }
                HomeTile(R.drawable.ic_settings, "SETTINGS", Modifier.weight(1f)) { vm.go(Screen.Settings) }
            }
            // act folders
            for (act in 1..4) {
                val missions = vm.cases.manifests.filter { it.act == act }
                Row(Modifier.padding(top = 20.dp), verticalAlignment = Alignment.Bottom) {
                    Text("ACT $act", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 1.2.sp, color = c.paper,
                        modifier = Modifier.background(c.ink).padding(horizontal = 10.dp, vertical = 5.dp))
                    Text("  " + ACTS[act - 1], fontFamily = Newsreader, fontWeight = FontWeight.SemiBold, fontSize = 18.sp, color = c.ink)
                }
                Column(Modifier.fillMaxWidth().padding(end = 4.dp, bottom = 4.dp).paper(if (c.isDark) c.paper else Color(0xFFEFD9A7), c.border, c.shadow, 4.dp).padding(8.dp),
                    verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    missions.forEach { MissionRow(vm, it, progress[it.id]) }
                }
            }
            Text("SCHEMA ZERO  ·  offline  ·  ${if (settings.darkTheme) "Night Shift" else "Paper Dossier"}", fontFamily = JetBrainsMono, fontSize = 9.sp, color = c.inkSoft,
                modifier = Modifier.padding(vertical = 18.dp).align(Alignment.CenterHorizontally))
        }
    }
}

@Composable
private fun HomeTile(icon: Int, label: String, modifier: Modifier, onClick: () -> Unit) {
    val c = Desk.colors
    Column(modifier.padding(end = 3.dp, bottom = 3.dp).paper(c.paper, c.border, c.shadow, 3.dp).clickable(onClick = onClick).padding(vertical = 10.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Icon(painterResource(icon), label, tint = c.ink, modifier = Modifier.size(24.dp))
        Text(label, fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 9.sp, letterSpacing = 0.8.sp, color = c.ink, modifier = Modifier.padding(top = 4.dp))
    }
}

@Composable
private fun MissionRow(vm: GameViewModel, m: CaseManifest, p: MissionProgress?) {
    val c = Desk.colors
    val unlocked = vm.isUnlocked(m)
    val solved = p?.status == MissionProgress.STATUS_SOLVED
    val done = p?.completed ?: emptySet()
    Row(Modifier.fillMaxWidth().background(if (unlocked) c.paper else c.deskEdge).border(1.5.dp, c.border).clickable(enabled = unlocked) { vm.openMission(m.id) }.padding(10.dp),
        verticalAlignment = Alignment.CenterVertically) {
        Text("%02d".format(m.number), fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = 26.sp, color = if (unlocked) c.crimson else c.inkSoft, modifier = Modifier.width(40.dp))
        Column(Modifier.weight(1f)) {
            Text(if (unlocked) m.title else "██████ ████", fontFamily = Newsreader, fontWeight = FontWeight.SemiBold, fontSize = 17.sp, color = if (unlocked) c.ink else c.inkSoft, maxLines = 1)
            Text(m.sqlBadge, fontFamily = JetBrainsMono, fontSize = 9.sp, color = c.inkSoft, maxLines = 1)
            Row(Modifier.padding(top = 5.dp), horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                m.checkpoints.forEach { cp ->
                    Box(Modifier.size(9.dp).clip(CircleShape).background(if (cp.id in done) c.highlight else Color.Transparent).border(1.dp, if (unlocked) c.border else c.inkSoft, CircleShape))
                }
            }
        }
        if (solved) Text("CLOSED", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 1.sp, color = c.crimson,
            modifier = Modifier.rotate(-8f).border(2.dp, c.crimson).padding(horizontal = 6.dp, vertical = 3.dp))
        else if (!unlocked) Icon(painterResource(R.drawable.ic_lock), "locked", tint = c.inkSoft, modifier = Modifier.size(20.dp))
        else Text("→", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 18.sp, color = c.ink)
    }
}

@Composable
private fun SubHeader(title: String, sub: String, onBack: () -> Unit) {
    val c = Desk.colors
    Row(Modifier.fillMaxWidth().padding(vertical = 10.dp), verticalAlignment = Alignment.CenterVertically) {
        Text("‹", fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = 32.sp, color = c.ink, modifier = Modifier.clickable(onClick = onBack).padding(end = 12.dp))
        Column {
            Text(title, fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = 28.sp, color = c.ink)
            Text(sub, fontFamily = JetBrainsMono, fontSize = 11.sp, color = c.inkSoft)
        }
    }
}

/** Story Archives: replay any unlocked cutscene. */
@Composable
fun ArchivesScreen(vm: GameViewModel) {
    val c = Desk.colors
    val unlocked by vm.unlockedCutscenes.collectAsState()
    val ctx = androidx.compose.ui.platform.LocalContext.current
    val infos = remember { Cutscenes.ALL.map { Cutscenes.load(ctx, it) } }
    DeskBackground {
        Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().verticalScroll(rememberScrollState()).padding(horizontal = 14.dp)) {
            SubHeader("Story Archives", "${unlocked.size} of ${infos.size} reels recovered") { vm.back() }
            infos.forEachIndexed { i, info ->
                val open = info.id in unlocked
                Row(Modifier.fillMaxWidth().padding(bottom = 10.dp, end = 4.dp).paper(if (open) c.paper else c.deskEdge, c.border, c.shadow, if (open) 4.dp else 0.dp)
                    .clickable(enabled = open) { vm.audio.duck(true); vm.go(Screen.Cutscene(info.id, Screen.Archives)) }.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                    Text("%02d".format(i + 1), fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = 26.sp, color = if (open) c.crimson else c.inkSoft, modifier = Modifier.width(42.dp))
                    Column(Modifier.weight(1f)) {
                        Text(if (open) info.title else if (info.id.contains("ending")) "Ending: ██████████" else "██████████", fontFamily = Newsreader, fontWeight = FontWeight.SemiBold, fontSize = 17.sp, color = if (open) c.ink else c.inkSoft)
                        Text(if (open) "${info.durationMs / 1000}s  ·  tap to replay" else "locked", fontFamily = JetBrainsMono, fontSize = 10.sp, color = c.inkSoft)
                    }
                    if (open) Text("▶", fontSize = 18.sp, color = c.ink) else Icon(painterResource(R.drawable.ic_lock), "locked", tint = c.inkSoft, modifier = Modifier.size(20.dp))
                }
            }
        }
    }
}

@Composable
fun SettingsScreen(vm: GameViewModel) {
    val c = Desk.colors
    val s by vm.settings.collectAsState()
    DeskBackground {
        Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().verticalScroll(rememberScrollState()).padding(horizontal = 14.dp)) {
            SubHeader("Settings", "saved on this device") { vm.back() }
            Column(Modifier.fillMaxWidth().padding(end = 4.dp, bottom = 4.dp).paper(c.paper, c.border, c.shadow, 4.dp).padding(14.dp), verticalArrangement = Arrangement.spacedBy(16.dp)) {
                Choice("THEME", listOf("PAPER DOSSIER", "NIGHT SHIFT"), if (s.darkTheme) 1 else 0) { i -> vm.updateSettings { it.copy(darkTheme = i == 1) } }
                val sizes = listOf(0.85f, 1f, 1.15f, 1.3f)
                Choice("CODE FONT SIZE", listOf("S", "M", "L", "XL"), sizes.indexOfFirst { it == s.fontScale }.coerceAtLeast(0)) { i -> vm.updateSettings { it.copy(fontScale = sizes[i]) } }
                val vols = listOf(0f, 0.3f, 0.6f, 1f)
                fun near(v: Float) = vols.indices.minBy { kotlin.math.abs(vols[it] - v) }
                Choice("SOUND EFFECTS", listOf("OFF", "LOW", "MID", "HIGH"), near(s.sfxVolume)) { i -> vm.updateSettings { it.copy(sfxVolume = vols[i]) } }
                Choice("AMBIENT LOOPS", listOf("OFF", "LOW", "MID", "HIGH"), near(s.musicVolume)) { i -> vm.updateSettings { it.copy(musicVolume = vols[i]) } }
                Choice("HAPTICS", listOf("ON", "OFF"), if (s.haptics) 0 else 1) { i -> vm.updateSettings { it.copy(haptics = i == 0) } }
            }
            Text("Player SQL only ever runs in the sandboxed incident database. Your save file is separate.", fontFamily = JetBrainsMono, fontSize = 10.sp, lineHeight = 15.sp, color = c.inkSoft, modifier = Modifier.padding(vertical = 14.dp))
        }
    }
}

@Composable
private fun Choice(label: String, options: List<String>, selected: Int, onPick: (Int) -> Unit) {
    val c = Desk.colors
    Column {
        Text(label, fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 1.2.sp, color = c.inkSoft)
        Row(Modifier.padding(top = 6.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
            options.forEachIndexed { i, o -> InkChip(o, { onPick(i) }, selected = i == selected) }
        }
    }
}

/** Debrief: the stamp slams, then hygiene score, SQL badge and next-mission routing. */
@Composable
fun DebriefScreen(vm: GameViewModel) {
    val c = Desk.colors
    val ui by vm.ui.collectAsState()
    val progress by vm.progress.collectAsState()
    val m = ui.manifest ?: return
    val ending = ui.ending
    val stamp = remember { Animatable(3f) }
    LaunchedEffect(Unit) {
        delay(350)
        stamp.animateTo(1f, tween(170))
        vm.stampLanded()
    }
    val p = progress
    val hygiene = (100 - (p?.noise ?: 0) / 2 - (p?.hintsUsed ?: 0) * 5 - ((p?.queries ?: 0) - m.checkpoints.size * 3).coerceAtLeast(0)).coerceIn(10, 100)
    val grade = when { hygiene >= 90 -> "S"; hygiene >= 75 -> "A"; hygiene >= 55 -> "B"; else -> "C" }
    DeskBackground {
        Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().verticalScroll(rememberScrollState()).padding(16.dp)) {
            Box {
                Column(Modifier.fillMaxWidth().padding(end = 5.dp, bottom = 5.dp).paper(c.paper, c.border, c.shadow, 5.dp)) {
                    Column(Modifier.padding(18.dp)) {
                        Text("DEBRIEF  ·  INCIDENT %02d".format(m.number), fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 1.4.sp, color = c.crimson)
                        Text(ending?.title ?: m.title, fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = 36.sp, lineHeight = 38.sp, color = c.ink)
                        Text(ending?.text?.ifBlank { null } ?: m.debrief.text, fontFamily = JetBrainsMono, fontSize = 12.sp, lineHeight = 18.sp, color = c.ink, modifier = Modifier.padding(top = 12.dp))
                        Spacer(Modifier.height(150.dp))
                        Box(Modifier.fillMaxWidth().height(2.dp).background(c.border))
                        Row(Modifier.padding(top = 14.dp), verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Text("QUERY HYGIENE", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 1.2.sp, color = c.inkSoft)
                                Row(verticalAlignment = Alignment.Bottom) {
                                    Text(grade, fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = 56.sp, color = c.crimson)
                                    Text("  $hygiene / 100", fontFamily = JetBrainsMono, fontWeight = FontWeight.SemiBold, fontSize = 14.sp, color = c.ink, modifier = Modifier.padding(bottom = 12.dp))
                                }
                            }
                            Column(horizontalAlignment = Alignment.End) {
                                Text("SQL BADGE EARNED", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 10.sp, letterSpacing = 1.2.sp, color = c.inkSoft)
                                Highlighted(m.debrief.badge.uppercase(), Modifier.padding(top = 6.dp), style = androidx.compose.ui.text.TextStyle(fontFamily = JetBrainsMono, fontWeight = FontWeight.ExtraBold, fontSize = 16.sp))
                            }
                        }
                        val secs = (p?.elapsedMs ?: 0) / 1000
                        Text("queries ${p?.queries ?: 0}   hints ${p?.hintsUsed ?: 0}   noise ${p?.noise ?: 0}%   time ${secs / 60}m ${secs % 60}s", fontFamily = JetBrainsMono, fontSize = 10.sp, color = c.inkSoft, modifier = Modifier.padding(top = 6.dp))
                    }
                    TornEdge(color = c.desk, top = true, seed = m.number + 40)
                }
                Tape(Modifier.align(Alignment.TopCenter).offset(y = (-9).dp), width = 90.dp, seed = 9)
                Image(painterResource(drawableId(ending?.stamp ?: m.debrief.stamp, R.drawable.stamp_case_closed)), "stamp",
                    Modifier.align(Alignment.Center).offset(y = 20.dp).width(250.dp).rotate(-9f).scale(stamp.value).alpha(if (stamp.value > 2.9f) 0f else 1f),
                    colorFilter = if (c.isDark && (ending?.stamp ?: m.debrief.stamp).contains("case_closed")) androidx.compose.ui.graphics.ColorFilter.tint(c.ink) else null)
            }
            Spacer(Modifier.height(18.dp))
            val next = vm.cases.next(m.id)
            if (next != null && !ui.daily) InkButton("NEXT INCIDENT: ${next.title.uppercase()}  →", { vm.nextMission() }, Modifier.fillMaxWidth())
            else if (m.finale != null) InkButton("REPLAY FOR ANOTHER ENDING", { vm.resetMission() }, Modifier.fillMaxWidth())
            InkButton("BACK TO THE GAZETTE", { vm.leaveMission() }, Modifier.padding(top = 10.dp).fillMaxWidth(), fill = c.paper, content = c.ink)
        }
    }
}

/** Daily Breach: one checkpoint a day against a closed incident, every table unlocked. */
@OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)
@Composable
fun DailyScreen(vm: GameViewModel) {
    val c = Desk.colors
    val d by vm.daily.collectAsState()
    val daily = d ?: return
    var text by remember { mutableStateOf(TextFieldValue("")) }
    var schema by remember { mutableStateOf(false) }
    val keyboard = LocalSoftwareKeyboardController.current
    val typing = androidx.compose.foundation.layout.WindowInsets.isImeVisible
    DeskBackground {
        Column(Modifier.fillMaxSize().statusBarsPadding().navigationBarsPadding().imePadding().padding(horizontal = 12.dp)) {
            SubHeader("Daily Breach", "from Incident %02d  ·  %s".format(daily.manifest.number, daily.manifest.title)) { vm.back() }
            Column(Modifier.fillMaxWidth().padding(end = 4.dp, bottom = 4.dp).paper(c.paper, c.border, c.shadow, 4.dp).padding(12.dp)) {
                Highlighted(if (daily.solved) "TRACED TODAY" else "TODAY'S TRACE")
                Text(daily.checkpoint.goal, fontFamily = JetBrainsMono, fontSize = 12.sp, lineHeight = 17.sp, color = c.ink, modifier = Modifier.padding(top = 6.dp))
                if (!typing) Text("No hints. No tutorial. One clean query.", fontFamily = JetBrainsMono, fontSize = 10.sp, color = c.inkSoft, modifier = Modifier.padding(top = 4.dp))
            }
            Spacer(Modifier.height(8.dp))
            Column(Modifier.fillMaxWidth().padding(end = 4.dp, bottom = 4.dp).paper(c.paper, c.border, c.shadow, 4.dp)) {
                SqlEditor(text, { text = it }, minLines = if (typing) 3 else 4, maxHeight = if (typing) 90 else 140)
                Box(Modifier.fillMaxWidth().height(1.5.dp).background(c.border))
                SqlAccessoryBar({ text = text.insert(it) })
                Row(Modifier.fillMaxWidth().padding(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    InkChip("SCHEMA", { schema = true })
                    Spacer(Modifier.weight(1f))
                    InkButton(if (daily.running) "RUNNING…" else "▶  RUN & VERIFY", { keyboard?.hide(); vm.runDaily(text.text) }, enabled = !daily.running && text.text.isNotBlank())
                }
            }
            Spacer(Modifier.height(8.dp))
            if (typing) Spacer(Modifier.weight(1f)) else Column(Modifier.fillMaxWidth().weight(1f).padding(end = 4.dp, bottom = 8.dp).paper(c.paper, c.border, c.shadow, 4.dp)) {
                val out = daily.outcome
                if (daily.message.isNotBlank()) Text(daily.message, fontFamily = JetBrainsMono, fontWeight = FontWeight.SemiBold, fontSize = 12.sp, lineHeight = 17.sp,
                    color = if (daily.solved && out?.ok == true && daily.message.startsWith("Breach")) c.green else c.crimson, modifier = Modifier.padding(10.dp))
                when {
                    out == null -> Text("Results land here.", fontFamily = JetBrainsMono, fontSize = 12.sp, color = c.inkSoft, modifier = Modifier.padding(12.dp))
                    !out.ok -> Text(out.error.orEmpty(), fontFamily = JetBrainsMono, fontSize = 12.sp, lineHeight = 17.sp, color = c.crimson, modifier = Modifier.padding(12.dp))
                    else -> {
                        Text("${out.totalRows} rows  ·  ${out.elapsedMs} ms", fontFamily = JetBrainsMono, fontSize = 10.sp, color = c.inkSoft, modifier = Modifier.padding(horizontal = 10.dp, vertical = 4.dp))
                        ResultGrid(out.columns, out.rows, Modifier.fillMaxSize())
                    }
                }
            }
        }
    }
    if (schema) SchemaDrawer(daily.manifest, daily.manifest.checkpoints.map { it.id }.toSet(), { schema = false }) { text = text.insert(it) }
}
