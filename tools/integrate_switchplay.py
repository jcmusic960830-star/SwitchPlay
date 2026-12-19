#!/usr/bin/env python3
"""Overlay the Switch Play launcher onto the pinned Eden Android application.

Eden remains the emulator implementation. This script adds a lightweight native
launcher activity and routes selected user-owned game documents to Eden's
existing EmulationActivity through ACTION_VIEW.
"""
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
ANDROID = ROOT / "third_party/eden/src/android"
MANIFEST = ANDROID / "app/src/main/AndroidManifest.xml"
JAVA = ANDROID / "app/src/main/java/app/switchplay/SwitchPlayActivity.kt"
GRADLE = ANDROID / "app/build.gradle.kts"
FRAGMENT = ANDROID / "app/src/main/java/org/yuzu/yuzu_emu/fragments/EmulationFragment.kt"

JAVA.parent.mkdir(parents=True, exist_ok=True)
JAVA.write_text(r'''// SPDX-FileCopyrightText: 2026 Switch Play contributors
// SPDX-License-Identifier: GPL-3.0-or-later
package app.switchplay

import android.app.DownloadManager
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.os.Environment
import android.view.Gravity
import android.view.View
import android.view.ViewGroup
import android.widget.*
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AlertDialog
import androidx.appcompat.app.AppCompatActivity
import org.json.JSONArray
import org.json.JSONObject
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors

class SwitchPlayActivity : AppCompatActivity() {
    private data class GameItem(val name: String, val description: String, val url: String, val hash: String = "")
    private data class Source(val name: String, val url: String)
    private val games = mutableListOf<Pair<String, Uri>>()
    private val catalog = mutableListOf<GameItem>()
    private val sources = mutableListOf<Source>()
    private val executor = Executors.newSingleThreadExecutor()
    private lateinit var content: LinearLayout
    private lateinit var status: TextView
    private val prefs by lazy { getSharedPreferences("switchplay_store", Context.MODE_PRIVATE) }

    private val openGame = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            runCatching { contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION) }
            val name = runCatching {
                contentResolver.query(uri, arrayOf(android.provider.OpenableColumns.DISPLAY_NAME), null, null, null)
                    ?.use { c -> if (c.moveToFirst()) c.getString(0) else null }
            }.getOrNull() ?: "已选游戏文件"
            if (games.none { it.second == uri }) {
                games += name to uri
                saveGames()
            }
            showLibrary()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = Color.rgb(12,16,22)
        window.navigationBarColor = Color.rgb(12,16,22)
        loadSources()
        loadGames()
        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(20), dp(24), dp(20), dp(12))
            setBackgroundColor(Color.rgb(12,16,22))
        }
        root.addView(TextView(this).apply {
            text = "SWITCH PLAY"; textSize = 13f; letterSpacing = .18f
            setTextColor(Color.rgb(159,232,112))
        })
        root.addView(TextView(this).apply {
            text = "游戏与资源中心"; textSize = 27f; setTextColor(Color.WHITE)
            setPadding(0,dp(6),0,dp(14))
        })
        val nav = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL }
        listOf("游戏库","资源商店","资源源").forEachIndexed { i, label ->
            nav.addView(Button(this).apply {
                text = label; isAllCaps = false
                setOnClickListener { when(i) { 0 -> showLibrary(); 1 -> showStore(); else -> showSources() } }
            }, LinearLayout.LayoutParams(0, dp(48), 1f))
        }
        root.addView(nav)
        status = TextView(this).apply {
            text = "资源仅从你添加并信任的来源读取"; textSize = 12f
            setTextColor(Color.LTGRAY); setPadding(0,dp(8),0,dp(8))
        }
        root.addView(status)
        val scroll = ScrollView(this)
        content = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        scroll.addView(content)
        root.addView(scroll, LinearLayout.LayoutParams(-1,0,1f))
        setContentView(root)
        importCompletedDownloads()
        showLibrary()
    }

    override fun onResume() {
        super.onResume()
        if (::content.isInitialized) importCompletedDownloads()
    }

    private fun importCompletedDownloads() {
        var changed = false
        runCatching {
            val manager = getSystemService(DOWNLOAD_SERVICE) as DownloadManager
            val cursor = manager.query(DownloadManager.Query().setFilterByStatus(DownloadManager.STATUS_SUCCESSFUL))
            cursor?.use { c ->
                val titleCol = c.getColumnIndex(DownloadManager.COLUMN_TITLE)
                val uriCol = c.getColumnIndex(DownloadManager.COLUMN_LOCAL_URI)
                while (c.moveToNext()) {
                    val local = if (uriCol >= 0) c.getString(uriCol) else null
                    val title = if (titleCol >= 0) c.getString(titleCol) else "已下载资源"
                    if (local != null && local.contains("/Download/SwitchPlay/")) {
                        val uri = Uri.parse(local)
                        if (games.none { it.second == uri }) {
                            games.add(title to uri)
                            changed = true
                        }
                    }
                }
            }
        }
        if (changed) {
            saveGames()
            if (::content.isInitialized) showLibrary()
        }
    }

    private fun loadGames() {
        val raw = prefs.getString("games", "[]") ?: "[]"
        runCatching {
            val array = JSONArray(raw)
            for (i in 0 until array.length()) {
                val item = array.getJSONObject(i)
                val uri = Uri.parse(item.getString("uri"))
                if (games.none { it.second == uri }) games.add(item.getString("name") to uri)
            }
        }
    }

    private fun saveGames() {
        val array = JSONArray()
        games.forEach { (name, uri) ->
            array.put(JSONObject().put("name", name).put("uri", uri.toString()))
        }
        prefs.edit().putString("games", array.toString()).apply()
    }

    private fun showLibrary() {
        content.removeAllViews()
        addHeading("我的游戏")
        addButton("＋ 导入 NSP / XCI 文件") { openGame.launch(arrayOf("*/*")) }
        if (games.isEmpty()) addNote("尚未导入游戏。你可以导入本机文件，或在资源商店下载明确授权的免费资源。")
        games.forEach { (name, uri) ->
            addButton("▶  $name") {
                val intent = Intent(Intent.ACTION_VIEW).apply {
                    setClassName(packageName, "org.yuzu.yuzu_emu.activities.EmulationActivity")
                    data = uri; addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                }
                runCatching { startActivity(intent) }.onFailure { toast("无法启动 Eden：${it.message}") }
            }
        }
    }

    private fun showStore() {
        content.removeAllViews()
        addHeading("资源商店")
        addNote("这里只展示你添加的资源源。请只添加官方、开源、免费或明确授权的目录。商业游戏请前往发行方/官方商店购买。")
        addButton("刷新所有资源源") { refreshCatalog() }
        if (catalog.isEmpty()) addNote("当前没有已加载的资源。进入“资源源”添加一个兼容目录后刷新。")
        catalog.forEach { item ->
            val card = LinearLayout(this).apply {
                orientation = LinearLayout.VERTICAL
                setPadding(dp(14),dp(12),dp(14),dp(12))
                setBackgroundColor(Color.rgb(26,34,43))
            }
            card.addView(TextView(this).apply { text = item.name; textSize = 17f; setTextColor(Color.WHITE) })
            card.addView(TextView(this).apply { text = item.description; textSize = 13f; setTextColor(Color.LTGRAY) })
            card.addView(Button(this).apply {
                text = "下载并保存到 Download/SwitchPlay"; isAllCaps = false
                isEnabled = item.url.startsWith("https://")
                setOnClickListener { enqueueDownload(item) }
            })
            content.addView(card, LinearLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply { bottomMargin = dp(10) })
        }
    }

    private fun showSources() {
        content.removeAllViews()
        addHeading("资源源管理")
        addNote("目录 JSON 格式：JSON 数组；每项包含 name、description、url，下载地址必须使用 HTTPS。只添加你信任的来源。")
        addButton("＋ 添加资源源") {
            val box = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL; setPadding(dp(16),0,dp(16),0) }
            val name = EditText(this).apply { hint = "资源源名称" }
            val url = EditText(this).apply { hint = "HTTPS JSON 目录地址" }
            box.addView(name); box.addView(url)
            AlertDialog.Builder(this).setTitle("添加资源源").setView(box)
                .setNegativeButton("取消",null).setPositiveButton("保存") { _,_ ->
                    val n=name.text.toString().trim(); val u=url.text.toString().trim()
                    if(n.isNotEmpty() && u.startsWith("https://")) {
                        sources.add(Source(n,u)); saveSources(); showSources()
                    } else toast("名称不能为空，地址必须使用 HTTPS")
                }.show()
        }
        if (sources.isEmpty()) addNote("尚未添加资源源。")
        sources.forEachIndexed { index, source ->
            addButton("${source.name}\n${source.url}\n点击移除此来源") {
                AlertDialog.Builder(this).setMessage("移除 ${source.name}？")
                    .setNegativeButton("取消",null).setPositiveButton("移除") { _,_ ->
                        sources.removeAt(index); saveSources(); showSources()
                    }.show()
            }
        }
    }

    private fun refreshCatalog() {
        if (sources.isEmpty()) { toast("请先添加资源源"); return }
        status.text = "正在读取资源目录…"
        catalog.clear()
        executor.execute {
            val errors = mutableListOf<String>()
            sources.forEach { source ->
                try {
                    val conn = (URL(source.url).openConnection() as HttpURLConnection).apply {
                        connectTimeout=12000; readTimeout=15000; requestMethod="GET"
                    }
                    try {
                        if(conn.responseCode !in 200..299) throw Exception("HTTP ${conn.responseCode}")
                        val body=conn.inputStream.bufferedReader().use { it.readText() }
                        val arr=JSONArray(body)
                        for(i in 0 until arr.length()) {
                            val o=arr.getJSONObject(i)
                            val url=o.optString("url")
                            if(url.startsWith("https://")) catalog.add(GameItem(
                                o.optString("name","未命名资源"),
                                o.optString("description",""),
                                url, o.optString("sha256","")
                            ))
                        }
                    } finally { conn.disconnect() }
                } catch(e:Exception) { errors.add("${source.name}: ${e.message}") }
            }
            runOnUiThread {
                status.text = "已加载 ${catalog.size} 项；失败 ${errors.size} 个资源源"
                if(errors.isNotEmpty()) toast(errors.joinToString("; ").take(220))
                showStore()
            }
        }
    }

    private fun enqueueDownload(item: GameItem) {
        try {
            val request=DownloadManager.Request(Uri.parse(item.url))
                .setTitle(item.name)
                .setDescription("Switch Play 授权资源下载")
                .setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED)
                .setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, "SwitchPlay/${safeName(item.name)}")
                .setAllowedOverMetered(true).setAllowedOverRoaming(false)
            val id=(getSystemService(DOWNLOAD_SERVICE) as DownloadManager).enqueue(request)
            toast("已加入系统下载队列（任务 $id）。完成后可从游戏库导入文件。")
        } catch(e:Exception) { toast("创建下载失败：${e.message}") }
    }

    private fun safeName(value:String)=value.replace(Regex("[^A-Za-z0-9._-]"),"_").take(80).ifBlank { "download.nsp" }
    private fun loadSources() {
        val raw=prefs.getString("sources","[]") ?: "[]"
        runCatching { val a=JSONArray(raw); for(i in 0 until a.length()) {
            val o=a.getJSONObject(i); sources.add(Source(o.getString("name"),o.getString("url")))
        } }
    }
    private fun saveSources() {
        val a=JSONArray(); sources.forEach { a.put(JSONObject().put("name",it.name).put("url",it.url)) }
        prefs.edit().putString("sources",a.toString()).apply()
    }
    private fun addHeading(value:String) { content.addView(TextView(this).apply {
        text=value; textSize=21f; setTextColor(Color.WHITE); setPadding(0,dp(8),0,dp(12))
    }) }
    private fun addNote(value:String) { content.addView(TextView(this).apply {
        text=value; textSize=13f; setTextColor(Color.LTGRAY); setPadding(0,dp(8),0,dp(12))
    }) }
    private fun addButton(value:String, action:()->Unit) { content.addView(Button(this).apply {
        text=value; isAllCaps=false; setOnClickListener { action() }
    },LinearLayout.LayoutParams(-1,ViewGroup.LayoutParams.WRAP_CONTENT).apply { bottomMargin=dp(8) }) }
    private fun toast(value:String) = Toast.makeText(this,value,Toast.LENGTH_LONG).show()
    private fun dp(value:Int)=(value*resources.displayMetrics.density).toInt()
}
''', encoding="utf-8")

ns = {"android": "http://schemas.android.com/apk/res/android"}
ET.register_namespace("android", ns["android"])
tree = ET.parse(MANIFEST)
root = tree.getroot()
app = root.find("application")
if app is None:
    raise SystemExit("AndroidManifest.xml has no application element")

# Keep Eden's original screen available internally, but make Switch Play the launcher.
for activity in app.findall("activity"):
    name = activity.get("{" + ns["android"] + "}name", "")
    if name == "org.yuzu.yuzu_emu.ui.main.MainActivity":
        for filt in list(activity.findall("intent-filter")):
            actions = [n.get("{" + ns["android"] + "}name") for n in filt.findall("action")]
            cats = [n.get("{" + ns["android"] + "}name") for n in filt.findall("category")]
            if "android.intent.action.MAIN" in actions and "android.intent.category.LAUNCHER" in cats:
                activity.remove(filt)

activity_name = "app.switchplay.SwitchPlayActivity"
if not any(a.get("{" + ns["android"] + "}name") == activity_name for a in app.findall("activity")):
    activity = ET.SubElement(app, "activity", {
        "{" + ns["android"] + "}name": activity_name,
        "{" + ns["android"] + "}exported": "true",
        "{" + ns["android"] + "}configChanges": "orientation|screenSize|smallestScreenSize|screenLayout|uiMode",
        "{" + ns["android"] + "}theme": "@style/Theme.AppCompat.Light.NoActionBar"
    })
    filt = ET.SubElement(activity, "intent-filter")
    ET.SubElement(filt, "action", {"{" + ns["android"] + "}name": "android.intent.action.MAIN"})
    ET.SubElement(filt, "category", {"{" + ns["android"] + "}name": "android.intent.category.LAUNCHER"})
tree.write(MANIFEST, encoding="utf-8", xml_declaration=True)

gradle = GRADLE.read_text(encoding="utf-8")
gradle = gradle.replace('applicationId = "dev.eden.eden_emulator"', 'applicationId = "app.switchplay"')
gradle = gradle.replace('manifestPlaceholders += mapOf("appNameBase" to "Eden")',
                        'manifestPlaceholders += mapOf("appNameBase" to "Switch Play")')
gradle = gradle.replace('manifestPlaceholders += mapOf("appNameBase" to "Eden Optimized")',
                        'manifestPlaceholders += mapOf("appNameBase" to "Switch Play Optimized")')
gradle = gradle.replace('manifestPlaceholders += mapOf("appNameBase" to "Eden Legacy")',
                        'manifestPlaceholders += mapOf("appNameBase" to "Switch Play Legacy")')
gradle = gradle.replace('manifestPlaceholders += mapOf("appNameBase" to "Eden ChromeOS")',
                        'manifestPlaceholders += mapOf("appNameBase" to "Switch Play ChromeOS")')
GRADLE.write_text(gradle, encoding="utf-8")

# Add visible diagnostics at the exact point where Eden rejects an ACTION_VIEW game URI.
fragment = FRAGMENT.read_text(encoding="utf-8")
old = """        } else if (intentUri != null) {
            intentGame = if (Game.extensions.contains(FileUtil.getExtension(intentUri))) {
                GameHelper.getGame(requireActivity().intent.data!!, false)
            } else {
                null
            }
        }
"""
new = """        } else if (intentUri != null) {
            val displayName = runCatching { FileUtil.getFilename(intentUri) }.getOrDefault("<无法读取文件名>")
            val extension = runCatching { FileUtil.getExtension(intentUri) }.getOrDefault("")
            Log.info("[SwitchPlay] ACTION_VIEW uri=$intentUri name=$displayName extension=$extension")
            intentGame = try {
                if (Game.extensions.contains(extension)) {
                    val parsedGame = GameHelper.getGame(intentUri, false)
                    if (parsedGame == null) {
                        Log.error("[SwitchPlay] Eden native GameMetadata.getIsValid returned false for $intentUri")
                        Toast.makeText(requireContext(), "Eden 无法读取或识别此文件。文件名：$displayName", Toast.LENGTH_LONG).show()
                    } else {
                        Log.info("[SwitchPlay] Game metadata accepted: $displayName")
                    }
                    parsedGame
                } else {
                    Log.error("[SwitchPlay] Unsupported game extension: $extension ($displayName)")
                    Toast.makeText(requireContext(), "不支持的文件格式：$extension", Toast.LENGTH_LONG).show()
                    null
                }
            } catch (error: Exception) {
                Log.error("[SwitchPlay] Game validation failed: ${error.message}")
                Toast.makeText(requireContext(), "读取游戏文件失败：${error.message ?: "未知错误"}", Toast.LENGTH_LONG).show()
                null
            }
        }
"""
if old not in fragment:
    raise SystemExit("Expected Eden intent parsing block not found; refusing to patch an unknown source version.")
fragment = fragment.replace(old, new, 1)
FRAGMENT.write_text(fragment, encoding="utf-8")
print("Switch Play launcher overlay and game URI diagnostics applied.")

