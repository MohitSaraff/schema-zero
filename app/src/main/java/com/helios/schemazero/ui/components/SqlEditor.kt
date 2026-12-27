package com.helios.schemazero.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.SpanStyle
import androidx.compose.ui.text.TextRange
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.buildAnnotatedString
import androidx.compose.ui.text.font.FontStyle
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardCapitalization
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.OffsetMapping
import androidx.compose.ui.text.input.TextFieldValue
import androidx.compose.ui.text.input.TransformedText
import androidx.compose.ui.text.input.VisualTransformation
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.helios.schemazero.ui.theme.DeskColors
import com.helios.schemazero.ui.theme.Desk
import com.helios.schemazero.ui.theme.JetBrainsMono
import com.helios.schemazero.ui.theme.LocalFontScale

object SqlHighlighter {
    val KEYWORDS = setOf(
        "SELECT", "FROM", "WHERE", "AND", "OR", "NOT", "IN", "IS", "NULL", "LIKE", "BETWEEN", "ORDER", "BY", "GROUP", "HAVING",
        "LIMIT", "OFFSET", "DISTINCT", "AS", "JOIN", "LEFT", "INNER", "OUTER", "CROSS", "ON", "UNION", "ALL", "WITH", "RECURSIVE",
        "CASE", "WHEN", "THEN", "ELSE", "END", "OVER", "PARTITION", "ASC", "DESC", "EXISTS", "UPDATE", "SET", "DELETE", "BEGIN",
        "TRANSACTION", "COMMIT", "ROLLBACK", "DROP", "TABLE", "EXPLAIN", "QUERY", "PLAN", "INSERT", "INTO", "VALUES", "USING",
    )
    val FUNCTIONS = setOf(
        "COUNT", "SUM", "AVG", "MIN", "MAX", "ROUND", "LAG", "LEAD", "ROW_NUMBER", "RANK", "DENSE_RANK", "COALESCE", "SUBSTR",
        "LENGTH", "UPPER", "LOWER", "STRFTIME", "DATE", "DATETIME", "JULIANDAY", "ABS", "CAST", "IFNULL", "NTILE", "REPLACE", "INSTR", "TRIM",
    )
    private val token = Regex("""--[^\n]*|'(?:[^']|'')*'?|[A-Za-z_][A-Za-z0-9_]*|\d+(?:\.\d+)?""")

    fun highlight(sql: String, c: DeskColors): AnnotatedString = buildAnnotatedString {
        append(sql)
        for (m in token.findAll(sql)) {
            val t = m.value
            val up = t.uppercase()
            val style = when {
                t.startsWith("--") -> SpanStyle(color = c.inkSoft, fontStyle = FontStyle.Italic)
                t.startsWith("'") -> SpanStyle(color = c.crimson)
                up in KEYWORDS -> if (c.isDark) SpanStyle(color = c.highlight, fontWeight = FontWeight.SemiBold)
                else SpanStyle(background = c.highlight, color = c.onHighlight, fontWeight = FontWeight.SemiBold)
                up in FUNCTIONS -> SpanStyle(color = c.cyan, fontWeight = FontWeight.SemiBold)
                t[0].isDigit() -> SpanStyle(color = if (c.isDark) c.green else Color(0xFF1F6B8C))
                else -> null
            }
            if (style != null) addStyle(style, m.range.first, m.range.last + 1)
        }
    }
}

private class SqlTransformation(private val c: DeskColors) : VisualTransformation {
    override fun filter(text: AnnotatedString) = TransformedText(SqlHighlighter.highlight(text.text, c), OffsetMapping.Identity)
}

/** Inserts [snippet] at the cursor, replacing any selection, adding spacing so tokens never glue together. */
fun TextFieldValue.insert(snippet: String): TextFieldValue {
    val start = selection.min
    val end = selection.max
    val before = text.substring(0, start)
    val after = text.substring(end)
    val pad = if (before.isNotEmpty() && !before.last().isWhitespace() && before.last() != '(' && before.last() != '.' &&
        snippet.firstOrNull()?.let { it.isLetterOrDigit() || it == '\'' || it == '*' || it == '=' || it == '<' || it == '>' } == true) " " else ""
    val tail = if (snippet.lastOrNull()?.isLetterOrDigit() == true || snippet.endsWith("*") || snippet.endsWith("=")) " " else ""
    val ins = pad + snippet + tail
    val caret = if (snippet.endsWith("()")) start + pad.length + snippet.length - 1 else if (snippet == "''") start + pad.length + 1 else start + ins.length
    return TextFieldValue(before + ins + after, TextRange(caret))
}

/** Paper SQL editor with a line-number gutter and yellow-highlighter keywords. */
@Composable
fun SqlEditor(
    value: TextFieldValue,
    onValueChange: (TextFieldValue) -> Unit,
    modifier: Modifier = Modifier,
    ghost: String = "",
    minLines: Int = 5,
    maxHeight: Int = 190,
) {
    val c = Desk.colors
    val size = 14.sp * LocalFontScale.current
    val style = TextStyle(fontFamily = JetBrainsMono, fontSize = size, lineHeight = size * 1.5f, color = c.ink)
    val transform = remember(c) { SqlTransformation(c) }
    val lines = maxOf(value.text.count { it == '\n' } + 1, minLines)
    Row(modifier.fillMaxWidth().heightIn(max = maxHeight.dp).verticalScroll(rememberScrollState())) {
        Column(Modifier.width(30.dp).background(c.deskEdge.copy(alpha = if (c.isDark) 1f else 0.5f)).padding(vertical = 10.dp)) {
            for (i in 1..lines) Text("$i", style = style.copy(color = c.inkSoft, textAlign = TextAlign.End), modifier = Modifier.fillMaxWidth().padding(end = 6.dp))
        }
        Box(Modifier.weight(1f).padding(horizontal = 10.dp, vertical = 10.dp)) {
            if (value.text.isEmpty()) {
                Text(ghost.ifBlank { "-- write SQL here" }, style = style.copy(color = c.inkSoft.copy(alpha = 0.6f)))
            }
            BasicTextField(
                value = value,
                onValueChange = onValueChange,
                textStyle = style,
                cursorBrush = SolidColor(c.crimson),
                visualTransformation = transform,
                keyboardOptions = KeyboardOptions(capitalization = KeyboardCapitalization.None, autoCorrectEnabled = false,
                    keyboardType = KeyboardType.Ascii, imeAction = ImeAction.None),
                minLines = minLines,
                modifier = Modifier.fillMaxWidth(),
            )
        }
    }
}

val ACCESSORY_KEYS = listOf(
    "SELECT", "FROM", "WHERE", "AND", "OR", "ORDER BY", "DESC", "LIMIT", "DISTINCT", "*", ",", "=", "''", "(", ")", "<", ">",
    "JOIN", "ON", "GROUP BY", "HAVING", "COUNT()", "SUM()", "AVG()", "AS", "LIKE", "IN", "WITH", "UNION", "OVER", "LAG()",
    "BEGIN", "UPDATE", "SET", "DELETE", "COMMIT", "ROLLBACK", ";",
)

/** Touch SQL accessory bar: one-tap keywords and punctuation above the keyboard. */
@Composable
fun SqlAccessoryBar(onInsert: (String) -> Unit, modifier: Modifier = Modifier, circled: String = "", writeMode: Boolean = false) {
    val keys = remember(writeMode) { if (writeMode) ACCESSORY_KEYS else ACCESSORY_KEYS.filterNot { it in setOf("BEGIN", "UPDATE", "SET", "DELETE", "COMMIT", "ROLLBACK") } }
    Row(modifier.fillMaxWidth().horizontalScroll(rememberScrollState()).padding(horizontal = 8.dp, vertical = 6.dp), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
        for (k in keys) {
            InkChip(k, { onInsert(k) }, selected = circled.isNotBlank() && k.startsWith(circled, ignoreCase = true),
                style = TextStyle(fontFamily = JetBrainsMono, fontWeight = FontWeight.SemiBold, fontSize = 12.sp))
        }
    }
}
