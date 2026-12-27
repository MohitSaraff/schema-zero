package com.helios.schemazero.ui.components

import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.drawText
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.helios.schemazero.ui.theme.Desk
import com.helios.schemazero.ui.theme.Inter
import com.helios.schemazero.ui.theme.JetBrainsMono
import com.helios.schemazero.ui.theme.LocalFontScale
import com.helios.schemazero.ui.theme.Newsreader
import java.util.Locale
import kotlin.math.abs
import kotlin.math.max

fun columnWidths(columns: List<String>, rows: List<List<String?>>, scale: Float = 1f): List<Dp> = columns.indices.map { i ->
    val longest = max(columns[i].length, rows.take(60).maxOfOrNull { it.getOrNull(i)?.length ?: 4 } ?: 4)
    (longest.coerceIn(4, 30) * 8.2f * scale + 20f).dp
}

/** Virtualized result grid. Tap a row to highlight it, long-press a cell to copy it. */
@OptIn(ExperimentalFoundationApi::class)
@Composable
fun ResultGrid(
    columns: List<String>,
    rows: List<List<String?>>,
    modifier: Modifier = Modifier,
    highlighted: Set<Int> = emptySet(),
    onRowTap: ((Int) -> Unit)? = null,
    onCellCopy: ((String) -> Unit)? = null,
    compact: Boolean = false,
) {
    val c = Desk.colors
    val scale = if (compact) 0.8f else LocalFontScale.current
    val widths = remember(columns, rows, scale) { columnWidths(columns, rows, scale) }
    val fs = (if (compact) 10.sp else 12.sp) * (if (compact) 1f else LocalFontScale.current)
    val cell = TextStyle(fontFamily = JetBrainsMono, fontSize = fs, color = c.ink)
    val vpad = if (compact) 3.dp else 7.dp
    Column(modifier.horizontalScroll(rememberScrollState())) {
        Row(Modifier.background(c.ink)) {
            columns.forEachIndexed { i, name ->
                Text(name, style = cell.copy(color = c.paper, fontWeight = FontWeight.SemiBold), maxLines = 1, overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.width(widths[i]).padding(horizontal = 8.dp, vertical = vpad))
            }
        }
        val body: @Composable (Int, List<String?>) -> Unit = { ri, row ->
            val hl = ri in highlighted
            Row(Modifier.background(if (hl) c.highlight else if (ri % 2 == 1) c.deskEdge.copy(alpha = if (c.isDark) 0.6f else 0.35f) else Color.Transparent)) {
                row.forEachIndexed { i, v ->
                    val base = Modifier.width(widths.getOrElse(i) { 80.dp })
                    val click = if (onRowTap != null || onCellCopy != null) base.combinedClickable(
                        onClick = { onRowTap?.invoke(ri) }, onLongClick = { onCellCopy?.invoke(v ?: "NULL") }) else base
                    Text(v ?: "NULL", maxLines = 1, overflow = TextOverflow.Ellipsis,
                        style = cell.copy(color = if (hl) c.onHighlight else if (v == null) c.inkSoft else c.ink),
                        modifier = click.padding(horizontal = 8.dp, vertical = vpad))
                }
            }
        }
        if (compact) rows.forEachIndexed { i, r -> body(i, r) }
        else LazyColumn(Modifier.fillMaxSize()) { itemsIndexed(rows) { i, r -> body(i, r) } }
    }
}

data class Series(val labels: List<String>, val values: List<Float>)

fun seriesOf(rows: List<List<String?>>, xCol: Int, yCol: Int, limit: Int = 24): Series {
    val pts = rows.take(limit).mapNotNull { r -> r.getOrNull(yCol)?.toFloatOrNull()?.let { (r.getOrNull(xCol) ?: "NULL") to it } }
    return Series(pts.map { it.first }, pts.map { it.second })
}

fun fmt(v: Float): String = when {
    abs(v) >= 1_000_000 -> String.format(Locale.US, "%.1fM", v / 1_000_000)
    abs(v) >= 10_000 -> String.format(Locale.US, "%.1fk", v / 1000)
    v == v.toLong().toFloat() -> v.toLong().toString()
    else -> String.format(Locale.US, "%.2f", v)
}

private val PIE = listOf(Color(0xFFF5C731), Color(0xFFC83E2B), Color(0xFF2BA8B8), Color(0xFF3A8C62), Color(0xFF7A6FB0), Color(0xFFE08A3C), Color(0xFF8A8478))

/** Ink-on-paper charts: BAR, LINE, PIE. */
@Composable
fun ResultChart(mode: String, series: Series, modifier: Modifier = Modifier, compact: Boolean = false) {
    val c = Desk.colors
    val measurer = rememberTextMeasurer()
    val label = TextStyle(fontFamily = JetBrainsMono, fontSize = if (compact) 8.sp else 10.sp, color = c.inkSoft)
    if (series.values.isEmpty()) {
        Box(modifier, contentAlignment = Alignment.Center) {
            Text("Pick a numeric Y column to chart.", style = label.copy(fontSize = 12.sp))
        }
        return
    }
    Canvas(modifier) {
        val n = series.values.size
        val maxV = max(series.values.max(), 0f)
        val minV = minOf(series.values.min(), 0f)
        val span = (maxV - minV).takeIf { it > 0f } ?: 1f
        val left = if (compact) 4f else 44.dp.toPx()
        val bottom = if (compact) 4f else 30.dp.toPx()
        val top = 10.dp.toPx()
        val w = size.width - left - 8.dp.toPx()
        val h = size.height - bottom - top
        fun y(v: Float) = top + h * (1 - (v - minV) / span)
        fun trim(s: String, max: Int) = if (s.length > max) s.take(max - 1) + "…" else s
        if (mode == "PIE") {
            val vals = series.values.map { abs(it) }
            val total = vals.sum().takeIf { it > 0 } ?: 1f
            val d = minOf(size.height - 12.dp.toPx(), size.width * (if (compact) 0.9f else 0.48f))
            val tl = Offset(8.dp.toPx(), (size.height - d) / 2)
            var start = -90f
            val shown = vals.take(6) + if (n > 6) listOf(vals.drop(6).sum()) else emptyList()
            shown.forEachIndexed { i, v ->
                val sweep = 360f * v / total
                drawArc(PIE[i % PIE.size], start, sweep, true, tl, Size(d, d))
                drawArc(c.border, start, sweep, true, tl, Size(d, d), style = Stroke(1.5.dp.toPx()))
                start += sweep
                val ly = 8.dp.toPx() + i * 17.dp.toPx()
                val lx = tl.x + d + 14.dp.toPx()
                // Skip legend rows that do not fit: drawText throws on negative constraints.
                if (!compact && lx + 40.dp.toPx() < size.width && ly + 16.dp.toPx() < size.height) {
                    drawRect(PIE[i % PIE.size], Offset(lx, ly + 2.dp.toPx()), Size(9.dp.toPx(), 9.dp.toPx()))
                    val name = if (i == 6) "other" else series.labels[i]
                    drawText(measurer, trim(name, 14) + "  " + (v * 100 / total).toInt() + "%", Offset(lx + 14.dp.toPx(), ly), label.copy(color = c.ink))
                }
            }
            return@Canvas
        }
        if (!compact) {
            for (i in 0..3) {
                val v = minV + span * i / 3
                drawLine(c.grid, Offset(left, y(v)), Offset(left + w, y(v)), 1f)
                drawText(measurer, fmt(v), Offset(2.dp.toPx(), y(v) - 7.dp.toPx()), label)
            }
        }
        drawLine(c.border, Offset(left, y(0f)), Offset(left + w, y(0f)), 2f)
        val slot = w / n
        val peak = series.values.indices.maxBy { series.values[it] }
        if (mode == "LINE") {
            val p = Path()
            series.values.forEachIndexed { i, v ->
                val x = left + slot * (i + 0.5f)
                if (i == 0) p.moveTo(x, y(v)) else p.lineTo(x, y(v))
            }
            drawPath(p, c.ink, style = Stroke(2.dp.toPx()))
            series.values.forEachIndexed { i, v ->
                val o = Offset(left + slot * (i + 0.5f), y(v))
                drawCircle(if (i == peak) c.crimson else c.highlight, 4.dp.toPx(), o)
                drawCircle(c.border, 4.dp.toPx(), o, style = Stroke(1.5.dp.toPx()))
            }
        } else {
            series.values.forEachIndexed { i, v ->
                val bw = slot * 0.68f
                val x = left + slot * i + (slot - bw) / 2
                val t = minOf(y(v), y(0f))
                val bh = abs(y(v) - y(0f)).coerceAtLeast(1f)
                drawRect(c.shadow, Offset(x + 2.dp.toPx(), t + 2.dp.toPx()), Size(bw, bh - 2.dp.toPx().coerceAtMost(bh)))
                drawRect(if (i == peak) c.crimson else c.highlight, Offset(x, t), Size(bw, bh))
                drawRect(c.border, Offset(x, t), Size(bw, bh), style = Stroke(1.5.dp.toPx()))
            }
        }
        if (!compact) {
            val every = max(1, n / 5)
            val chars = ((slot * every) / 6.5.dp.toPx()).toInt().coerceIn(3, 14)
            for (i in 0 until n step every) {
                drawText(measurer, trim(series.labels[i], chars), Offset(left + slot * i + 2.dp.toPx(), size.height - bottom + 6.dp.toPx()), label)
            }
        }
    }
}

/** KPI summary: one big number plus aggregate footnotes. */
@Composable
fun KpiSummary(title: String, series: Series, totalRows: Int, modifier: Modifier = Modifier, compact: Boolean = false) {
    val c = Desk.colors
    Column(modifier.verticalScroll(rememberScrollState()).padding(if (compact) 6.dp else 14.dp), verticalArrangement = Arrangement.Center) {
        Text(title.uppercase(), fontFamily = Inter, fontWeight = FontWeight.Bold, fontSize = if (compact) 8.sp else 10.sp, letterSpacing = 1.sp, color = c.inkSoft)
        val v = series.values
        val big = if (v.isEmpty()) totalRows.toString() else if (v.size == 1) fmt(v[0]) else fmt(v.sum())
        Text(big, fontFamily = Newsreader, fontWeight = FontWeight.Bold, fontSize = if (compact) 30.sp else 44.sp, lineHeight = if (compact) 32.sp else 46.sp, color = c.crimson)
        val sub = when {
            v.isEmpty() -> "rows returned"
            v.size == 1 -> series.labels.firstOrNull().orEmpty()
            else -> "sum  ·  avg ${fmt(v.average().toFloat())}  ·  min ${fmt(v.min())}  ·  max ${fmt(v.max())}"
        }
        Text(sub, fontFamily = JetBrainsMono, fontSize = if (compact) 8.sp else 11.sp, color = c.ink)
        if (!compact) {
            Box(Modifier.padding(top = 8.dp).fillMaxWidth().height(2.dp).background(c.border))
            Text("$totalRows row${if (totalRows == 1) "" else "s"} in result", fontFamily = JetBrainsMono, fontSize = 11.sp, color = c.inkSoft, modifier = Modifier.padding(top = 6.dp))
        }
    }
}
