package com.helios.schemazero

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import com.helios.schemazero.ui.screens.StoryCutsceneScreen
import com.helios.schemazero.ui.theme.SchemaZeroTheme
import dagger.hilt.android.AndroidEntryPoint

@AndroidEntryPoint
class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContent {
            SchemaZeroTheme {
                StoryCutsceneScreen("cutscene_prologue") { }
            }
        }
    }
}
