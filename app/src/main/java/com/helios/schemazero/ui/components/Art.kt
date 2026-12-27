package com.helios.schemazero.ui.components

import androidx.compose.foundation.Image
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.helios.schemazero.R
import com.helios.schemazero.ui.theme.Desk

@Composable
fun drawableId(name: String, fallback: Int = R.drawable.crest_helios_ai): Int {
    val ctx = LocalContext.current
    return remember(name) { ctx.resources.getIdentifier(name, "drawable", ctx.packageName).takeIf { it != 0 } ?: fallback }
}

/** Ink-framed comic portrait with an offset shadow. */
@Composable
fun Portrait(name: String, size: Dp, modifier: Modifier = Modifier, shadow: Dp = 3.dp) {
    val c = Desk.colors
    Box(modifier.padding(end = shadow, bottom = shadow).drawBehind { drawRect(c.shadow, Offset(shadow.toPx(), shadow.toPx()), this.size) }) {
        Image(painterResource(drawableId(name)), name, contentScale = ContentScale.Crop, modifier = Modifier.size(size).border(2.dp, c.border))
    }
}

fun speakerName(id: String): String = when (id.lowercase()) {
    "maya" -> "MAYA CHEN  ·  LEAD NIGHT-SHIFT ENGINEER"
    "marcus" -> "MARCUS REED  ·  VP INFRASTRUCTURE"
    "aura" -> "AURA  ·  INCIDENT ASSISTANT"
    "leviathan" -> "UNKNOWN PROCESS"
    else -> id.uppercase()
}
