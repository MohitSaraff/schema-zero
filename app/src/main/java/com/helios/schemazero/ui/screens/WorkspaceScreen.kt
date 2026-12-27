package com.helios.schemazero.ui.screens

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.imePadding
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.isImeVisible
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.helios.schemazero.GameViewModel
import com.helios.schemazero.R
import com.helios.schemazero.WorkspaceTab
import com.helios.schemazero.ui.components.DeskBackground
import com.helios.schemazero.ui.components.paper
import com.helios.schemazero.ui.theme.Desk
import com.helios.schemazero.ui.theme.Inter
import com.helios.schemazero.ui.theme.JetBrainsMono
import com.helios.schemazero.ui.theme.Newsreader
import kotlinx.coroutines.delay

@OptIn(androidx.compose.foundation.layout.ExperimentalLayoutApi::class)
@Composable
fun WorkspaceScreen(vm: GameViewModel) {
    val ui by vm.ui.collectAsState()
    val progress by vm.progress.collectAsState()
    val comms by vm.comms.collectAsState()
    val m = ui.manifest ?: return
    val c = Desk.colors
    val done = progress?.completed ?: emptySet()

    DeskBackground {
        Column(Modifier.fillMaxSize().statusBarsPadding().imePadding()) {
            // Persistent top bar: case number, checkpoint pips, detection meter.
            Row(Modifier.fillMaxWidth().background(c.paper).padding(horizontal = 10.dp, vertical = 8.dp), verticalAlignment = Alignment.CenterVertically) {
                Text("‹", fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = 28.sp, color = c.ink,
                    modifier = Modifier.clickable { vm.back() }.padding(horizontal = 8.dp))
                Column(Modifier.weight(1f)) {
                    Text(if (ui.daily) "DAILY BREACH" else "INCIDENT %02d  ·  ACT %d".format(m.number, m.act), fontFamily = Inter, fontWeight = FontWeight.Bold,
                        fontSize = 9.sp, letterSpacing = 1.2.sp, color = c.crimson)
                    Text(m.title, fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = 17.sp, color = c.ink, maxLines = 1, overflow = TextOverflow.Ellipsis)
                }
                Row(horizontalArrangement = Arrangement.spacedBy(4.dp), modifier = Modifier.padding(horizontal = 8.dp)) {
                    m.checkpoints.forEachIndexed { i, cp ->
                        val ok = cp.id in done
                        Box(Modifier.size(18.dp).clip(CircleShape).background(if (ok) c.highlight else c.paper).border(1.5.dp, c.border, CircleShape), contentAlignment = Alignment.Center) {
                            Text(if (ok) "✓" else "${i + 1}", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 9.sp, color = if (ok) c.onHighlight else c.ink)
                        }
                    }
                }
                DetectionMeter(progress?.noise ?: 0)
            }
            Box(Modifier.fillMaxWidth().height(2.dp).background(c.border))

            Box(Modifier.weight(1f).fillMaxWidth()) {
                when (ui.workspaceTab) {
                    WorkspaceTab.QUERY -> QueryDesk(vm, Modifier.fillMaxSize())
                    WorkspaceTab.BOARD -> BoardScreen(vm, Modifier.fillMaxSize())
                    WorkspaceTab.COMMS -> CommsScreen(vm, Modifier.fillMaxSize())
                    WorkspaceTab.DOSSIER -> DossierScreen(vm, Modifier.fillMaxSize())
                }
                ToastSlip(vm, Modifier.align(Alignment.TopCenter))
            }

            if (!WindowInsets.isImeVisible) Box(Modifier.fillMaxWidth().height(2.dp).background(c.border))
            if (!WindowInsets.isImeVisible) Row(Modifier.fillMaxWidth().background(c.paper).navigationBarsPadding()) {
                val unread = comms.count { !it.read }
                NavItem("QUERY", R.drawable.ic_query, ui.workspaceTab == WorkspaceTab.QUERY, 0, Modifier.weight(1f)) { vm.setWorkspaceTab(WorkspaceTab.QUERY) }
                NavItem("BOARD", R.drawable.ic_board, ui.workspaceTab == WorkspaceTab.BOARD, 0, Modifier.weight(1f)) { vm.setWorkspaceTab(WorkspaceTab.BOARD) }
                NavItem("COMMS", R.drawable.ic_comms, ui.workspaceTab == WorkspaceTab.COMMS, unread, Modifier.weight(1f)) { vm.setWorkspaceTab(WorkspaceTab.COMMS) }
                NavItem("DOSSIER", R.drawable.ic_dossier, ui.workspaceTab == WorkspaceTab.DOSSIER, 0, Modifier.weight(1f)) { vm.setWorkspaceTab(WorkspaceTab.DOSSIER) }
            }
        }
    }
}

@Composable
private fun NavItem(label: String, icon: Int, selected: Boolean, badge: Int, modifier: Modifier, onClick: () -> Unit) {
    val c = Desk.colors
    Box(modifier.clickable(onClick = onClick).background(if (selected) c.highlight else Color.Transparent).padding(vertical = 8.dp), contentAlignment = Alignment.Center) {
        val tint = if (selected) c.onHighlight else c.ink
        Column(horizontalAlignment = Alignment.CenterHorizontally) {
            Box {
                Icon(painterResource(icon), label, tint = tint, modifier = Modifier.size(22.dp))
                if (badge > 0) {
                    Box(Modifier.align(Alignment.TopEnd).offset(x = 9.dp, y = (-5).dp).size(16.dp).clip(CircleShape).background(c.crimson), contentAlignment = Alignment.Center) {
                        Text("$badge", color = Color.White, fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 9.sp)
                    }
                }
            }
            Text(label, fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 9.sp, letterSpacing = 1.sp, color = tint, modifier = Modifier.padding(top = 2.dp))
        }
    }
}

/** System Noise: fills crimson as broad scans alert the swarm. */
@Composable
fun DetectionMeter(noise: Int) {
    val c = Desk.colors
    val f by animateFloatAsState(noise / 100f, label = "noise")
    Column(horizontalAlignment = Alignment.End) {
        Text("NOISE $noise%", fontFamily = JetBrainsMono, fontWeight = FontWeight.SemiBold, fontSize = 9.sp, color = if (noise >= 60) c.crimson else c.inkSoft)
        Box(Modifier.padding(top = 3.dp).width(58.dp).height(8.dp).border(1.5.dp, c.border)) {
            Box(Modifier.fillMaxWidth(f).height(8.dp).background(if (noise >= 60) c.crimson else if (noise >= 30) c.highlight else c.green))
        }
    }
}

@Composable
private fun ToastSlip(vm: GameViewModel, modifier: Modifier) {
    val ui by vm.ui.collectAsState()
    val c = Desk.colors
    val t = ui.toast
    LaunchedEffect(t?.id) {
        if (t != null) {
            delay(if (t.good) 2600 else 5200)
            vm.clearToast()
        }
    }
    AnimatedVisibility(t != null, modifier, enter = slideInVertically { -it } + fadeIn(), exit = slideOutVertically { -it } + fadeOut()) {
        val shown = t ?: return@AnimatedVisibility
        Row(Modifier.padding(horizontal = 14.dp, vertical = 10.dp).fillMaxWidth()
            .paper(if (shown.good) c.highlight else c.paper, c.border, c.shadow, 4.dp)
            .clickable { vm.clearToast() }.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
            Text(if (shown.good) "✓" else "✕", fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 16.sp, color = if (shown.good) c.onHighlight else c.crimson)
            Spacer(Modifier.width(10.dp))
            Text(shown.text, fontFamily = JetBrainsMono, fontSize = 12.sp, lineHeight = 17.sp, color = if (shown.good) c.onHighlight else c.ink)
        }
    }
}
