package app.switchplay

import android.content.Intent
import android.net.Uri
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.grid.GridCells
import androidx.compose.foundation.lazy.grid.LazyVerticalGrid
import androidx.compose.foundation.lazy.grid.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.FolderOpen
import androidx.compose.material.icons.filled.Gamepad
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.documentfile.provider.DocumentFile

data class GameEntry(val name: String, val uri: Uri)

class MainActivity : ComponentActivity() {
    private var onFolderPicked: ((Uri?) -> Unit)? = null
    private val folderPicker = registerForActivityResult(ActivityResultContracts.OpenDocumentTree()) { uri ->
        if (uri != null) {
            contentResolver.takePersistableUriPermission(
                uri, Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION
            )
        }
        onFolderPicked?.invoke(uri)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent {
            var games by remember { mutableStateOf(emptyList<GameEntry>()) }
            var folderLabel by remember { mutableStateOf("尚未選擇遊戲資料夾") }
            var showInfo by remember { mutableStateOf(false) }

            MaterialTheme(colorScheme = darkColorScheme(
                primary = Color(0xFF9FE870),
                secondary = Color(0xFFB9C7D5),
                background = Color(0xFF0C1015),
                surface = Color(0xFF171E26)
            )) {
                val wide = LocalConfiguration.current.screenWidthDp >= 600
                Surface(Modifier.fillMaxSize(), color = MaterialTheme.colorScheme.background) {
                    Column(Modifier.fillMaxSize().padding(horizontal = if (wide) 32.dp else 20.dp)) {
                        Row(Modifier.fillMaxWidth().padding(top = 26.dp, bottom = 22.dp),
                            verticalAlignment = Alignment.CenterVertically) {
                            Column(Modifier.weight(1f)) {
                                Text("SWITCH PLAY", color = MaterialTheme.colorScheme.primary,
                                    fontSize = 13.sp, fontWeight = FontWeight.Bold, letterSpacing = 2.sp)
                                Text("遊戲庫", color = Color.White, fontSize = 30.sp, fontWeight = FontWeight.Bold)
                            }
                            Icon(Icons.Default.Gamepad, null, tint = MaterialTheme.colorScheme.primary,
                                modifier = Modifier.size(34.dp))
                        }
                        Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF1B2631)),
                            shape = RoundedCornerShape(22.dp), modifier = Modifier.fillMaxWidth()) {
                            Column(Modifier.padding(18.dp)) {
                                Text("你的遊戲，集中管理", color = Color.White, fontSize = 19.sp,
                                    fontWeight = FontWeight.SemiBold)
                                Spacer(Modifier.height(6.dp))
                                Text(folderLabel, color = Color(0xFFB9C7D5), fontSize = 13.sp)
                                Spacer(Modifier.height(14.dp))
                                Button(onClick = {
                                    onFolderPicked = { uri ->
                                        if (uri != null) {
                                            val dir = DocumentFile.fromTreeUri(this@MainActivity, uri)
                                            folderLabel = dir?.name ?: "已選擇資料夾"
                                            games = dir?.listFiles().orEmpty()
                                                .filter { file ->
                                                    file.isFile && file.name?.substringAfterLast('.')?.lowercase()
                                                        ?.let { extension -> extension == "nsp" || extension == "xci" } == true
                                                }
                                                .map { GameEntry(it.name ?: "未命名遊戲", it.uri) }
                                        }
                                    }
                                    folderPicker.launch(null)
                                }) {
                                    Icon(Icons.Default.FolderOpen, null)
                                    Spacer(Modifier.width(8.dp))
                                    Text("選擇遊戲資料夾")
                                }
                            }
                        }
                        Spacer(Modifier.height(22.dp))
                        Row(verticalAlignment = Alignment.CenterVertically) {
                            Text("我的遊戲", color = Color.White, fontSize = 20.sp, fontWeight = FontWeight.Bold,
                                modifier = Modifier.weight(1f))
                            Text("${games.size} 個檔案", color = Color(0xFF9AA9B8), fontSize = 13.sp)
                        }
                        Spacer(Modifier.height(12.dp))
                        if (games.isEmpty()) {
                            Box(Modifier.fillMaxWidth().weight(1f), contentAlignment = Alignment.Center) {
                                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                    Icon(Icons.Default.Gamepad, null, tint = Color(0xFF536474),
                                        modifier = Modifier.size(56.dp))
                                    Spacer(Modifier.height(12.dp))
                                    Text("遊戲庫目前是空的", color = Color.White, fontWeight = FontWeight.Medium)
                                    Text("選擇包含你合法取得之 .NSP / .XCI 檔案的資料夾",
                                        color = Color(0xFF91A0AE), fontSize = 12.sp)
                                }
                            }
                        } else {
                            LazyVerticalGrid(columns = GridCells.Adaptive(minSize = if (wide) 210.dp else 145.dp),
                                modifier = Modifier.weight(1f), horizontalArrangement = Arrangement.spacedBy(12.dp),
                                verticalArrangement = Arrangement.spacedBy(12.dp)) {
                                items(games) { game ->
                                    Card(colors = CardDefaults.cardColors(containerColor = Color(0xFF1A222B)),
                                        shape = RoundedCornerShape(16.dp)) {
                                        Column(Modifier.padding(14.dp)) {
                                            Box(Modifier.fillMaxWidth().height(90.dp)
                                                .background(Color(0xFF263544), RoundedCornerShape(12.dp)),
                                                contentAlignment = Alignment.Center) {
                                                Icon(Icons.Default.Gamepad, null,
                                                    tint = MaterialTheme.colorScheme.primary,
                                                    modifier = Modifier.size(38.dp))
                                            }
                                            Spacer(Modifier.height(10.dp))
                                            Text(game.name, color = Color.White, maxLines = 2,
                                                fontWeight = FontWeight.Medium)
                                            Text("尚未連接模擬器核心", color = Color(0xFFE4B86A), fontSize = 11.sp)
                                        }
                                    }
                                }
                            }
                        }
                        Row(Modifier.fillMaxWidth().padding(vertical = 14.dp),
                            horizontalArrangement = Arrangement.SpaceBetween) {
                            Text("SWITCH PLAY  •  0.1.0", color = Color(0xFF667787), fontSize = 11.sp)
                            TextButton(onClick = { showInfo = true }) {
                                Icon(Icons.Default.Settings, null)
                                Spacer(Modifier.width(4.dp)); Text("設定 / 關於")
                            }
                        }
                    }
                }
                if (showInfo) AlertDialog(
                    onDismissRequest = { showInfo = false },
                    title = { Text("Switch Play 開發預覽") },
                    text = { Text("目前版本已建立折疊屏自適應遊戲庫與資料夾掃描。Switch 模擬器核心尚未整合，因此此版本不會啟動遊戲。下一階段需依 Eden GPL-3.0+ 條款整合並重新編譯原生核心。") },
                    confirmButton = { TextButton(onClick = { showInfo = false }) { Text("知道了") } }
                )
            }
        }
    }
}
