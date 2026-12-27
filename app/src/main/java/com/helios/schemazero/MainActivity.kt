package com.helios.schemazero

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.BackHandler
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.viewModels
import androidx.compose.animation.Crossfade
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import com.helios.schemazero.ui.screens.ArchivesScreen
import com.helios.schemazero.ui.screens.BootScreen
import com.helios.schemazero.ui.screens.BriefingScreen
import com.helios.schemazero.ui.screens.DailyScreen
import com.helios.schemazero.ui.screens.DebriefScreen
import com.helios.schemazero.ui.screens.HomeScreen
import com.helios.schemazero.ui.screens.SettingsScreen
import com.helios.schemazero.ui.screens.StoryCutsceneScreen
import com.helios.schemazero.ui.screens.WorkspaceScreen
import com.helios.schemazero.ui.theme.SchemaZeroTheme
import dagger.hilt.android.AndroidEntryPoint

@AndroidEntryPoint
class MainActivity : ComponentActivity() {
    private val vm: GameViewModel by viewModels()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            val settings by vm.settings.collectAsState()
            val screen by vm.screen.collectAsState()
            LaunchedEffect(settings.darkTheme) {
                val transparent = android.graphics.Color.TRANSPARENT
                val style = if (settings.darkTheme) SystemBarStyle.dark(transparent) else SystemBarStyle.light(transparent, transparent)
                enableEdgeToEdge(style, style)
            }
            SchemaZeroTheme(dark = settings.darkTheme, fontScale = settings.fontScale) {
                BackHandler(enabled = screen !is Screen.Cutscene) { if (!vm.back()) finish() }
                Crossfade(screen, label = "screen") { s ->
                    when (s) {
                        Screen.Boot -> BootScreen(vm)
                        Screen.Home -> HomeScreen(vm)
                        Screen.Archives -> ArchivesScreen(vm)
                        Screen.Settings -> SettingsScreen(vm)
                        Screen.Briefing -> BriefingScreen(vm)
                        Screen.Workspace -> WorkspaceScreen(vm)
                        Screen.Debrief -> DebriefScreen(vm)
                        Screen.Daily -> DailyScreen(vm)
                        is Screen.Cutscene -> StoryCutsceneScreen(s.id, settings.musicVolume.coerceAtLeast(settings.sfxVolume)) { vm.cutsceneFinished(s) }
                    }
                }
            }
        }
    }

    override fun onStop() {
        super.onStop()
        vm.audio.pauseMusic()
    }

    override fun onStart() {
        super.onStart()
        vm.audio.resumeMusic()
    }
}
