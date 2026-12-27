package com.helios.schemazero.data

import android.content.Context
import com.helios.schemazero.sandbox.CaseManifest
import com.helios.schemazero.sandbox.SqlSandboxEngine
import dagger.hilt.android.qualifiers.ApplicationContext
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File
import javax.inject.Inject
import javax.inject.Singleton

/** Loads case manifests and owns the sandboxed incident database copy. */
@Singleton
class CaseRepository @Inject constructor(@ApplicationContext private val context: Context) {

    val manifests: List<CaseManifest> by lazy {
        (1..12).map { n ->
            CaseManifest.parse(context.assets.open("cases/incident_%02d.json".format(n)).bufferedReader().use { it.readText() })
        }
    }

    fun manifest(id: String): CaseManifest = manifests.first { it.id == id }

    fun next(id: String): CaseManifest? = manifests.getOrNull(manifests.indexOfFirst { it.id == id } + 1)

    private val sandboxDir: File get() = File(context.filesDir, "sandbox").apply { mkdirs() }
    private val activeFile: File get() = File(sandboxDir, "active_incident.sqlite")
    private val marker: File get() = File(sandboxDir, "active_incident.id")

    /**
     * Copies the pre-built case file into filesDir/sandbox/active_incident.sqlite.
     * Read-only missions reuse an existing copy; [reset] forces a pristine one (case reset, Act 4 retry).
     */
    suspend fun openSandbox(manifest: CaseManifest, unlocked: Set<String>, reset: Boolean = false): SqlSandboxEngine =
        withContext(Dispatchers.IO) {
            val same = marker.exists() && marker.readText() == manifest.id && activeFile.exists()
            if (reset || !same) {
                listOf("", "-journal", "-wal", "-shm").forEach { File(activeFile.path + it).delete() }
                context.assets.open("cases/${manifest.database}").use { input ->
                    activeFile.outputStream().use { input.copyTo(it) }
                }
                marker.writeText(manifest.id)
            }
            SqlSandboxEngine(activeFile.absolutePath, manifest, unlocked)
        }
}
