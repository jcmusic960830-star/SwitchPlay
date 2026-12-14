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

import android.app.Activity
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Bundle
import android.view.Gravity
import android.view.ViewGroup
import android.widget.Button
import android.widget.LinearLayout
import android.widget.TextView
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity

class SwitchPlayActivity : AppCompatActivity() {
    private val games = mutableListOf<Pair<String, Uri>>()
    private lateinit var list: LinearLayout
    private lateinit var empty: TextView

    private val openGame = registerForActivityResult(ActivityResultContracts.OpenDocument()) { uri ->
        if (uri != null) {
            contentResolver.takePersistableUriPermission(uri, Intent.FLAG_GRANT_READ_URI_PERMISSION)
            val name = runCatching {
                contentResolver.query(uri, arrayOf(android.provider.OpenableColumns.DISPLAY_NAME), null, null, null)
                    ?.use { cursor -> if (cursor.moveToFirst()) cursor.getString(0) else null }
            }.getOrNull() ?: "已選擇的遊戲檔案"
            if (games.none { it.second == uri }) games += name to uri
            renderGames()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.statusBarColor = Color.rgb(12, 16, 22)
        window.navigationBarColor = Color.rgb(12, 16, 22)

        val root = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(dp(22), dp(28), dp(22), dp(18))
            setBackgroundColor(Color.rgb(12, 16, 22))
        }
        val brand = TextView(this).apply {
            text = "SWITCH PLAY"
            textSize = 13f
            letterSpacing = .18f
            setTextColor(Color.rgb(159, 232, 112))
        }
        val heading = TextView(this).apply {
            text = "游戏库"
            textSize = 30f
            setTextColor(Color.WHITE)
            setPadding(0, dp(8), 0, dp(18))
        }
        val intro = TextView(this).apply {
            text = "导入你合法取得的游戏文件，然后交由 Eden 模拟器核心启动。"
            textSize = 14f
            setTextColor(Color.rgb(185, 199, 213))
        }
        val add = Button(this).apply {
            text = "＋  导入游戏文件"
            setOnClickListener { openGame.launch(arrayOf("*/*")) }
        }
        empty = TextView(this).apply {
            text = "尚未匯入遊戲\n支援 .NSP / .XCI 等 Eden 可識別格式"
            textSize = 14f
            gravity = Gravity.CENTER
            setTextColor(Color.rgb(145, 160, 174))
            setPadding(0, dp(34), 0, dp(34))
        }
        list = LinearLayout(this).apply { orientation = LinearLayout.VERTICAL }
        val footer = TextView(this).apply {
            text = "SWITCH PLAY  •  Eden core  •  arm64"
            textSize = 11f
            setTextColor(Color.rgb(102, 119, 135))
            setPadding(0, dp(20), 0, 0)
        }
        root.addView(brand)
        root.addView(heading)
        root.addView(intro)
        root.addView(add, LinearLayout.LayoutParams(-1, dp(54)).apply { topMargin = dp(18) })
        root.addView(empty, LinearLayout.LayoutParams(-1, 0, 1f))
        root.addView(list)
        root.addView(footer)
        setContentView(root)
    }

    private fun renderGames() {
        list.removeAllViews()
        empty.visibility = if (games.isEmpty()) android.view.View.VISIBLE else android.view.View.GONE
        games.forEach { (name, uri) ->
            val button = Button(this).apply {
                text = "▶  $name"
                isAllCaps = false
                setOnClickListener {
                    val launch = Intent(Intent.ACTION_VIEW).apply {
                        setClassName(packageName, "org.yuzu.yuzu_emu.activities.EmulationActivity")
                        data = uri
                        addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
                    }
                    runCatching { startActivity(launch) }.onFailure {
                        android.widget.Toast.makeText(this@SwitchPlayActivity,
                            "无法打开模拟器，请检查应用安装状态。", android.widget.Toast.LENGTH_LONG).show()
                    }
                }
            }
            list.addView(button, ViewGroup.LayoutParams(-1, dp(58)))
        }
    }

    private fun dp(value: Int): Int = (value * resources.displayMetrics.density).toInt()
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
                        Log.info("[SwitchPlay] Game metadata accepted: ${parsedGame.title}")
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

