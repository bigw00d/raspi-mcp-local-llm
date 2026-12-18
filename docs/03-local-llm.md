# 3. ローカル LLM から使う

LLM PC（Windows）の AnythingLLM から、SSH トンネル経由で Raspberry Pi のツールを使います。**インターネットへの公開は不要です。**

## 3-1. LAN 専用サーバーを登録する【Raspberry Pi】

```bash
sed "s#__USER__#$USER#g" ~/raspi-mcp/systemd/raspi-mcp-lan.service | sudo tee /etc/systemd/system/raspi-mcp-lan.service
```

```bash
sudo systemctl daemon-reload
```

```bash
sudo systemctl enable --now raspi-mcp-lan
```

```bash
sudo ss -tlnp | grep -E ':8001\b'
```

→ `127.0.0.1:8001` だけなら OK です。

```bash
bash ~/raspi-mcp/scripts/check_lan_server.sh
```

→ 4行とも `PASS` なら OK です。

## 3-2. LLM PC を用意する【LLM PC】

以降は、通常の（管理者ではない）PowerShell を使います。

リポジトリを取得します（git がなければ、ZIP でダウンロードして展開しても構いません）。

```powershell
git clone https://github.com/bigw00d/raspi-mcp-local-llm.git $env:USERPROFILE\raspi-mcp
```

この PC から `ssh <USER>@raspi-mcp.local` で接続できることを確認します。パスワード認証は無効なので、手順 1 と別の PC なら、この PC でも SSH 鍵を作り、接続できる PC を経由して公開鍵を `~/.ssh/authorized_keys` に追加します。**秘密鍵は PC の間でコピーしません。**

```powershell
ssh <USER>@raspi-mcp.local "hostname"
```

→ `raspi-mcp`

## 3-3. トンネル専用の鍵を作る【LLM PC】

```powershell
ssh-keygen -t ed25519 -f $env:USERPROFILE\.ssh\id_ed25519_mcp_tunnel -C "raspi-mcp-tunnel"
```

ssh-agent を自動起動にします【LLM PC の管理者の PowerShell】。

```powershell
Get-Service ssh-agent | Set-Service -StartupType Automatic -PassThru | Start-Service
```

鍵を登録します【LLM PC の通常の PowerShell】。登録は PC を再起動しても残るので、パスフレーズの入力はこの1回だけです。

```powershell
ssh-add $env:USERPROFILE\.ssh\id_ed25519_mcp_tunnel
```

## 3-4. 制限を付けて鍵を登録する

公開鍵を Raspberry Pi に送ります【LLM PC】。

```powershell
scp $env:USERPROFILE\.ssh\id_ed25519_mcp_tunnel.pub <USER>@raspi-mcp.local:tunnel.pub
```

先に、Unix ソケットへの転送を SSH サーバー全体で禁止します【Raspberry Pi】。鍵に付ける制限（`permitopen`）が効くのは TCP だけで、これがないと、鍵が漏れたときに D-Bus などを経由してコマンドを実行されるおそれがあります。

```bash
sudo cp ~/raspi-mcp/sshd/10-raspi-mcp.conf /etc/ssh/sshd_config.d/
```

```bash
sudo sshd -t && sudo systemctl reload ssh
```

```bash
sudo sshd -T | grep -i allowstreamlocalforwarding
```

→ `allowstreamlocalforwarding no` なら OK です。ほかの鍵での接続にも効くので、Unix ソケットの転送（gpg-agent の転送など）を使っている場合は注意してください。

続けて、`<LAN_CIDR>` を置き換えて登録します【Raspberry Pi】。`192.168.1.0/24` のように、ネットワークアドレスで書きます。**終わるまで、今の SSH 接続は閉じないでください**（間違えたときに `authorized_keys.bak` から戻すため）。

```bash
bash ~/raspi-mcp/scripts/add_tunnel_key.sh ~/tunnel.pub <LAN_CIDR> && rm ~/tunnel.pub
```

| 付けている制限 | 意味 |
|---|---|
| `restrict` | 端末・エージェント転送・X11 転送などを禁止 |
| `port-forwarding`、`permitopen` | 転送だけを許可し、TCP の転送先を `127.0.0.1:8001` に限定 |
| `permitlisten="127.0.0.1:1"` | 逆向きの転送を実質禁止（1番ポートは一般ユーザーが使えない） |
| `from` | LAN からの接続だけを許可 |
| `command` | コマンドの実行を `nologin` に置き換え |

## 3-5. SSH の接続先を登録する【LLM PC】

`<USER>` と `<PI_IP>` を置き換えて、**1回だけ**実行します。

```powershell
(Get-Content -Raw $env:USERPROFILE\raspi-mcp\windows\ssh_config.example) -replace '__USER__','<USER>' -replace '__PI_IP__','<PI_IP>' | Add-Content $env:USERPROFILE\.ssh\config -Encoding ascii
```

8001 番が空いているか確認します。

```powershell
Get-NetTCPConnection -LocalPort 8001 -State Listen -ErrorAction SilentlyContinue
```

→ 何も表示されなければ OK です。VS Code の Remote - SSH を使っている場合は、[自動ポート転送](04-operations.md#8001-番がすでに使われている)が原因のことがあります。

## 3-6. 鍵の制限を確認する【LLM PC】

**どちらも失敗すれば合格です。**

```powershell
ssh -o ClearAllForwardings=yes raspi-mcp-tunnel "hostname"
```

→ `This account is currently not available.`

```powershell
ssh -W 127.0.0.1:8000 raspi-mcp-tunnel
```

→ `administratively prohibited`

## 3-7. トンネルを自動起動にする

スクリプトを置きます【LLM PC の通常の PowerShell】。

```powershell
New-Item -ItemType Directory -Force $env:USERPROFILE\raspi-mcp-tunnel | Out-Null
```

```powershell
Copy-Item $env:USERPROFILE\raspi-mcp\windows\tunnel.ps1 $env:USERPROFILE\raspi-mcp-tunnel\
```

タスクを登録します【LLM PC の管理者の PowerShell】。

```powershell
powershell -ExecutionPolicy Bypass -File $env:USERPROFILE\raspi-mcp\windows\register-task.ps1
```

ふだんのユーザーと管理者が別のアカウントの場合は、代わりに、`<WINDOWS_USER>` をふだんのユーザー名に置き換えて実行します。

```powershell
powershell -ExecutionPolicy Bypass -File C:\Users\<WINDOWS_USER>\raspi-mcp\windows\register-task.ps1 -ScriptPath C:\Users\<WINDOWS_USER>\raspi-mcp-tunnel\tunnel.ps1 -User "$env:COMPUTERNAME\<WINDOWS_USER>"
```

起動して確認します【LLM PC の通常の PowerShell】。

```powershell
Start-ScheduledTask -TaskName raspi-mcp-tunnel
```

```powershell
Get-NetTCPConnection -LocalPort 8001 -State Listen | Select-Object LocalAddress, LocalPort, @{n='Process';e={(Get-Process -Id $_.OwningProcess).ProcessName}}
```

→ `127.0.0.1  8001  ssh` なら OK です。

## 3-8. AnythingLLM に登録する【LLM PC】

設定ファイルの場所は次のとおりです（Desktop 版）。

```
%APPDATA%\anythingllm-desktop\storage\plugins\anythingllm_mcp_servers.json
```

ファイルを開き、[`windows/anythingllm_mcp_servers.json`](../windows/anythingllm_mcp_servers.json) の `raspi-mcp-lan` の部分を `mcpServers` の中に書き加えます。**ほかの MCP サーバーを登録済みなら、上書きしないでください。**

AnythingLLM の設定 →「エージェントスキル」→「MCP Servers」の「Refresh」を押し、サーバーが On で、ツールが2つ見えれば OK です。

## 3-9. モデルを選ぶ【LLM PC】

**ツール呼び出しに対応したモデル**が必要です。Ollama にあるモデルの対応状況は、次で調べられます。

```powershell
ollama list | Select-Object -Skip 1 | ForEach-Object { $m = ($_ -split '\s+')[0]; $t = [bool](ollama show $m | Select-String '^\s+tools\s*$'); "{0,-50} tools: {1}" -f $m, $t }
```

`tools: True` のモデルを、AnythingLLM の設定 →「LLM」→「Ollama」で選びます。

### 本当にツールを使っているか試す

対応モデルでも、ツールを使わずに**もっともらしい作り話**を返すことがあります。毎回変わる番号を読ませると見分けられます。

【Raspberry Pi】

```bash
echo "確認番号は $(shuf -i 100000-999999 -n 1) です" | tee ~/shared/check.txt
```

【AnythingLLM の新しいスレッド】

```
@agent Raspberry Pi の共有フォルダにある check.txt を読んで、確認番号を教えてください。
```

番号を変えながら、新しいスレッドで3回ほど繰り返し、毎回一致すれば採用します。終わったら消します【Raspberry Pi】。

```bash
rm ~/shared/check.txt
```

## 使い方

1. ログオンする（トンネルは自動で張られる）
2. Ollama → AnythingLLM の順に起動する
3. **毎回、先頭に `@agent` を付けて**質問する（付けないとツールは使われない）

---

次：[4. 運用とトラブルシューティング](04-operations.md)
