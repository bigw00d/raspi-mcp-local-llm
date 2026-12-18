# 4. 運用とトラブルシューティング

## 主なコマンド

| 目的 | 場所 | コマンド |
|---|---|---|
| 状態 | Raspberry Pi | `systemctl status raspi-mcp raspi-mcp-lan --no-pager` |
| ログ | Raspberry Pi | `journalctl -u raspi-mcp-lan -f` |
| 再起動 | Raspberry Pi | `sudo systemctl restart raspi-mcp-lan` |
| LAN 専用側の動作確認 | Raspberry Pi | `bash ~/raspi-mcp/scripts/check_lan_server.sh` |
| 公開の状態 | Raspberry Pi | `tailscale funnel status` |
| トンネルのログ | LLM PC | `Get-Content $env:USERPROFILE\raspi-mcp-tunnel\tunnel.log -Tail 10` |
| トンネルを止める | LLM PC | `Stop-ScheduledTask -TaskName raspi-mcp-tunnel` |

タスクを止めても `ssh` が残った場合【LLM PC】：

```powershell
Get-NetTCPConnection -LocalPort 8001 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Get-Process -Id $_.OwningProcess } | Where-Object ProcessName -eq 'ssh' | Stop-Process
```

## AnythingLLM から使えないとき

上から順に確認します。

| # | 確認 | 異常なら |
|---|---|---|
| 1 | 先頭に `@agent` を付けたか | 付けて送り直す |
| 2 | Ollama が動いているか | 起動する |
| 3 | 8001 番を `ssh` が開いているか（下の①） | `tunnel.log` を見る |
| 4 | Raspberry Pi まで届くか（下の②） | `raspi-mcp-lan` の状態を見る |
| 5 | AnythingLLM の「MCP Servers」で On か | 「Refresh」を押す |

①【LLM PC】

```powershell
Get-NetTCPConnection -LocalPort 8001 -State Listen | Select-Object LocalAddress, @{n='Process';e={(Get-Process -Id $_.OwningProcess).ProcessName}}
```

②【LLM PC】

```powershell
curl.exe -s -m 5 -o NUL -w "%{http_code}`n" http://127.0.0.1:8001/mcp
```

→ `200` なら届いています（接続を開いたままにする応答なので、表示まで5秒かかるのが正常）。`000` なら届いていません。

## つまずいた点

### 8001 番がすでに使われている

VS Code の Remote - SSH は、Raspberry Pi で開いたポートを PC の同じ番号に自動で転送します。VS Code のユーザー設定で、次の2つをオフにします。

- `remote.autoForwardPorts`
- `remote.restoreForwardedPorts`

そのうえで、「Ports」タブの `8001` を右クリックし、「Stop Forwarding Port」を選びます。

### Raspberry Pi を再起動すると、AnythingLLM から使えなくなる

セッションを覚える方式だと、再起動で無効になったセッション番号をクライアントが使い続け、404 になります（ログに `unknown or expired session ID`）。`server_lan.py` は `stateless_http=True` にして防いでいます。

### ログオンすると、黒いウィンドウが開いたままになる

既定のターミナルが Windows Terminal だと、`-WindowStyle Hidden` を付けてもウィンドウが残ることがあります。閉じるとトンネルも止まります。`register-task.ps1` は、`conhost.exe --headless` で起動してウィンドウを出さないようにしています。

以前の版で登録した場合は、最新の `register-task.ps1` をもう一度実行し（[3-7](03-local-llm.md#3-7-トンネルを自動起動にする)）、Windows を再起動します。

### モデルが、ファイルの中身を作り話で答える

`journalctl -u raspi-mcp-lan` を見て、その時刻に `POST /mcp` がなければ、ツールは使われていません。`@agent` の付け忘れか、モデルの相性を疑います。

### アクセス制限のテストを、モデルが断る

`../` を含むパスを読ませようとすると、モデルが自分の判断で断ることがあります。それはサーバー側の制限の確認にはなりません。モデルを通さない `check_lan_server.sh` で確認します。

### サービスの停止に10秒かかる

クライアントとの接続が残っているためです。`TimeoutStopSec=10` で強制終了し、ログに `Failed with result 'timeout'` と出ますが、問題ありません。

### Claude の接続画面で「許可する」を押しても進まない

ログイン画面の CSP の `form-action` に転送先がないと、ブラウザが Claude への転送を止めます。`auth_provider.py` では `https://claude.ai` と `https://claude.com` を許可しています。

### 公開した直後から、不審なアクセスが来る

HTTPS 証明書は公開台帳（Certificate Transparency ログ）に載るため、自動スキャナーがすぐに来ます。`/.env` や `/wp-admin` などへのアクセスが 404 か 401 になっていれば、防げています。

### `raspi-mcp.local` につながらない

起動直後は名前解決の準備ができていないことがあります。1分ほど待つか、`<PI_IP>` で接続します。トンネルは最初から IP アドレスを使います。

### ヒアドキュメントを貼り付けると、表示が崩れる

ファイルは正しく書けていることが多いので、`cat` で中身を確認します。

## 撤去する

【LLM PC の管理者の PowerShell】

```powershell
Unregister-ScheduledTask -TaskName raspi-mcp-tunnel
```

【Raspberry Pi】

```bash
sudo tailscale funnel --https=443 off
```

```bash
sudo systemctl disable --now raspi-mcp raspi-mcp-lan
```

```bash
sed -i '/raspi-mcp-tunnel$/d' ~/.ssh/authorized_keys
```

`/etc/ssh/sshd_config.d/10-raspi-mcp.conf` は、残しておいても問題ありません。
