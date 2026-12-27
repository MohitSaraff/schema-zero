package com.helios.schemazero.ui.theme

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color

/** The tactile palette. Paper Dossier is the default; Night Shift is the optional dark SOC theme. */
@Immutable
data class DeskColors(
    val desk: Color,
    val deskEdge: Color,
    val grid: Color,
    val paper: Color,
    val paperAlt: Color,
    val ink: Color,
    val inkSoft: Color,
    val border: Color,
    val shadow: Color,
    val highlight: Color,
    val onHighlight: Color,
    val crimson: Color,
    val tape: Color,
    val green: Color,
    val cyan: Color,
    val isDark: Boolean,
)

val PaperDossier = DeskColors(
    desk = Color(0xFFEBE4D4), deskEdge = Color(0xFFDFD6C3), grid = Color(0xFFDDD4C0),
    paper = Color(0xFFFAF8F3), paperAlt = Color(0xFFFFFFFF),
    ink = Color(0xFF18181B), inkSoft = Color(0xFF6B675F), border = Color(0xFF18181B), shadow = Color(0xFF18181B),
    highlight = Color(0xFFF5C731), onHighlight = Color(0xFF18181B), crimson = Color(0xFFC83E2B),
    tape = Color(0xBFE3D5B3), green = Color(0xFF3A8C62), cyan = Color(0xFF2BA8B8), isDark = false,
)

val NightShift = DeskColors(
    desk = Color(0xFF121214), deskEdge = Color(0xFF0C0C0E), grid = Color(0xFF1C1C20),
    paper = Color(0xFF1B1B1F), paperAlt = Color(0xFF222227),
    ink = Color(0xFFECECEF), inkSoft = Color(0xFF9A9AA3), border = Color(0xFF2C2C32), shadow = Color(0xFF000000),
    highlight = Color(0xFFF5C731), onHighlight = Color(0xFF18181B), crimson = Color(0xFFE2543F),
    tape = Color(0x59E3D5B3), green = Color(0xFF58B487), cyan = Color(0xFF4FC3D2), isDark = true,
)

val LocalDesk = staticCompositionLocalOf { PaperDossier }

/** Multiplier applied to code/result text from the font-size setting. */
val LocalFontScale = staticCompositionLocalOf { 1f }

object Desk {
    val colors: DeskColors
        @Composable get() = LocalDesk.current
}

@Composable
fun SchemaZeroTheme(dark: Boolean = false, fontScale: Float = 1f, content: @Composable () -> Unit) {
    val c = if (dark) NightShift else PaperDossier
    val scheme = if (dark) {
        darkColorScheme(primary = c.highlight, onPrimary = c.onHighlight, secondary = c.crimson, background = c.desk,
            onBackground = c.ink, surface = c.paper, onSurface = c.ink, error = c.crimson, outline = c.border)
    } else {
        lightColorScheme(primary = c.ink, onPrimary = c.paper, secondary = c.crimson, background = c.desk,
            onBackground = c.ink, surface = c.paper, onSurface = c.ink, error = c.crimson, outline = c.border)
    }
    CompositionLocalProvider(LocalDesk provides c, LocalFontScale provides fontScale) {
        MaterialTheme(colorScheme = scheme, typography = SchemaTypography, content = content)
    }
}
