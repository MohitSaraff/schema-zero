package com.helios.schemazero.ui.components

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxScope
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.helios.schemazero.ui.theme.Desk
import com.helios.schemazero.ui.theme.Inter
import kotlin.random.Random

/** Graph-paper desk: the background of every screen. */
@Composable
fun DeskBackground(modifier: Modifier = Modifier, cell: Dp = 24.dp, content: @Composable BoxScope.() -> Unit = {}) {
    val c = Desk.colors
    Box(
        modifier.fillMaxSize().background(c.desk).drawBehind {
            val step = cell.toPx()
            var x = 0f
            while (x < size.width) { drawLine(c.grid, Offset(x, 0f), Offset(x, size.height), 1f); x += step }
            var y = 0f
            while (y < size.height) { drawLine(c.grid, Offset(0f, y), Offset(size.width, y), 1f); y += step }
            drawRect(Brush.radialGradient(listOf(Color.Transparent, c.deskEdge.copy(alpha = 0.55f)),
                center = Offset(size.width / 2, size.height / 2), radius = size.maxDimension * 0.75f))
        },
        content = content,
    )
}

/** Flat offset ink shadow + ink border: the signature paper slab. */
fun Modifier.paper(fill: Color, border: Color, shadow: Color, offset: Dp = 4.dp, stroke: Dp = 2.dp): Modifier =
    this.drawBehind {
        val o = offset.toPx()
        if (o > 0f) drawRect(shadow, topLeft = Offset(o, o), size = size)
        drawRect(fill)
    }.border(stroke, border)

@Composable
fun PaperCard(
    modifier: Modifier = Modifier,
    fill: Color = Desk.colors.paper,
    shadow: Dp = 4.dp,
    padding: PaddingValues = PaddingValues(14.dp),
    content: @Composable BoxScope.() -> Unit,
) {
    val c = Desk.colors
    Box(modifier.padding(end = shadow, bottom = shadow).paper(fill, c.border, c.shadow, shadow).padding(padding), content = content)
}

/** A strip of translucent masking tape with ragged ends. */
@Composable
fun Tape(modifier: Modifier = Modifier, width: Dp = 64.dp, height: Dp = 20.dp, angle: Float = -6f, seed: Int = 1) {
    val color = Desk.colors.tape
    Canvas(modifier.size(width, height).rotate(angle)) {
        val r = Random(seed)
        val p = Path()
        val steps = 5
        p.moveTo(r.nextFloat() * 4f, 0f)
        p.lineTo(size.width - r.nextFloat() * 4f, 0f)
        for (i in 1..steps) p.lineTo(size.width - r.nextFloat() * 6f, size.height * i / steps)
        p.lineTo(r.nextFloat() * 4f, size.height)
        for (i in steps - 1 downTo 0) p.lineTo(r.nextFloat() * 6f, size.height * i / steps)
        p.close()
        drawPath(p, color)
        drawLine(Color.White.copy(alpha = 0.18f), Offset(6f, size.height * 0.3f), Offset(size.width - 6f, size.height * 0.3f), 2f)
    }
}

/** Torn paper edge. [top] = tear along the top of the strip, paper below it. */
@Composable
fun TornEdge(modifier: Modifier = Modifier, color: Color = Desk.colors.paper, top: Boolean = false, seed: Int = 7, height: Dp = 10.dp) {
    val ink = Desk.colors.border
    Canvas(modifier.fillMaxWidth().height(height)) {
        val r = Random(seed)
        val pts = mutableListOf<Offset>()
        var x = 0f
        while (x < size.width) {
            pts += Offset(x, r.nextFloat() * size.height * 0.85f)
            x += 6f + r.nextFloat() * 12f
        }
        pts += Offset(size.width, r.nextFloat() * size.height * 0.85f)
        val p = Path()
        if (top) {
            p.moveTo(0f, size.height)
            pts.forEach { p.lineTo(it.x, it.y) }
            p.lineTo(size.width, size.height)
        } else {
            p.moveTo(0f, 0f)
            pts.forEach { p.lineTo(it.x, size.height - it.y) }
            p.lineTo(size.width, 0f)
        }
        p.close()
        drawPath(p, color)
        for (i in 0 until pts.size - 1) {
            val a = pts[i]
            val b = pts[i + 1]
            if (top) drawLine(ink, a, b, 2f) else drawLine(ink, Offset(a.x, size.height - a.y), Offset(b.x, size.height - b.y), 2f)
        }
    }
}

/** Yellow highlighter swipe behind a label. */
@Composable
fun Highlighted(text: String, modifier: Modifier = Modifier, style: TextStyle = TextStyle(fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 11.sp, letterSpacing = 1.sp), color: Color = Desk.colors.highlight) {
    Text(text, style = style, color = Desk.colors.onHighlight, modifier = modifier.background(color).padding(horizontal = 6.dp, vertical = 2.dp))
}

/** Chunky ink-bordered button that presses into its own shadow. */
@Composable
fun InkButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    fill: Color = Desk.colors.highlight,
    content: Color = Desk.colors.onHighlight,
    enabled: Boolean = true,
    compact: Boolean = false,
) {
    val c = Desk.colors
    val source = remember { MutableInteractionSource() }
    val pressed by source.collectIsPressedAsState()
    val lift = if (pressed || !enabled) 0.dp else 3.dp
    Box(modifier.padding(end = 3.dp, bottom = 3.dp)) {
        Box(
            Modifier.offset(x = 3.dp - lift, y = 3.dp - lift)
                .paper(if (enabled) fill else c.deskEdge, c.border, c.shadow, lift)
                .clickable(source, null, enabled = enabled, onClick = onClick)
                .padding(horizontal = if (compact) 10.dp else 16.dp, vertical = if (compact) 7.dp else 11.dp),
            contentAlignment = Alignment.Center,
        ) {
            Text(text, color = if (enabled) content else c.inkSoft, fontFamily = Inter, fontWeight = FontWeight.Bold,
                fontSize = if (compact) 11.sp else 13.sp, letterSpacing = 0.8.sp, maxLines = 1)
        }
    }
}

/** Small ink-bordered chip (accessory bar, result modes, thread colours). */
@Composable
fun InkChip(text: String, onClick: () -> Unit, modifier: Modifier = Modifier, selected: Boolean = false, style: TextStyle? = null) {
    val c = Desk.colors
    Box(
        modifier.background(if (selected) c.highlight else c.paper).border(1.5.dp, c.border).clickable(onClick = onClick)
            .padding(horizontal = 10.dp, vertical = 7.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text(text, color = if (selected) c.onHighlight else c.ink, maxLines = 1,
            style = style ?: TextStyle(fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = 11.sp, letterSpacing = 0.6.sp))
    }
}


/** Turns ==clue== markers from case manifests into highlighter strokes. */
fun marked(text: String, highlight: Color, onHighlight: Color): androidx.compose.ui.text.AnnotatedString = androidx.compose.ui.text.buildAnnotatedString {
    text.split("==").forEachIndexed { i, part ->
        if (i % 2 == 1) {
            pushStyle(androidx.compose.ui.text.SpanStyle(background = highlight, color = onHighlight, fontWeight = androidx.compose.ui.text.font.FontWeight.SemiBold))
            append(part); pop()
        } else append(part)
    }
}
