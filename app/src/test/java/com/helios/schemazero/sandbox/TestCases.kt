package com.helios.schemazero.sandbox

import java.io.File
import java.nio.file.Files

object TestCases {
    private val dir: File = listOf("src/main/assets/cases", "app/src/main/assets/cases")
        .map { File(it) }.first { it.isDirectory }

    fun manifest(n: Int): CaseManifest =
        CaseManifest.parse(File(dir, "incident_%02d.json".format(n)).readText())

    /** Fresh private copy of the incident database, like the app's sandbox copy. */
    fun freshDb(n: Int): String {
        val tmp = Files.createTempFile("incident_%02d_".format(n), ".sqlite").toFile()
        tmp.deleteOnExit()
        File(dir, "incident_%02d.sqlite".format(n)).copyTo(tmp, overwrite = true)
        return tmp.absolutePath
    }

    fun engine(n: Int, allTables: Boolean = false): SqlSandboxEngine {
        val m = manifest(n)
        val unlocked = if (allTables) m.tables.map { it.name }.toSet() - m.revokedTables.toSet() else m.unlockedTables(emptySet())
        return SqlSandboxEngine(freshDb(n), m, unlocked)
    }
}
