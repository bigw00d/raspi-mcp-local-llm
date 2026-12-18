# 1. Raspberry Pi の準備

【】は、操作する機器を表します。`<...>` は自分の環境の値に置き換えてください（[一覧](../README.md#置き換える値)）。

## 1-1. SSH 鍵を作る【PC】

```powershell
ssh-keygen -t ed25519 -C "raspi-mcp"
```

```powershell
Get-Content $env:USERPROFILE\.ssh\id_ed25519.pub | Set-Clipboard
```

## 1-2. OS を書き込む【PC】

Raspberry Pi Imager で、**Raspberry Pi OS Lite (64-bit)** を microSD に書き込みます。

| 項目 | 設定 |
|---|---|
| ホスト名 | `raspi-mcp` |
| ユーザー | `<USER>` と強いパスワード（`pi` は避ける） |
| Wi-Fi | 有線 LAN で使うなら空欄（PC の Wi-Fi 情報が自動で入ることがあるので消す） |
| SSH | 「Use public key authentication」を選び、1-1 の公開鍵を貼る |

起動したら、ルーターの設定で IP アドレスを固定（DHCP 固定割当）し、`<PI_IP>` を控えます。

## 1-3. 接続して更新する

【PC】

```powershell
ssh <USER>@raspi-mcp.local
```

ここで登録されるホスト鍵は、手順 3 のトンネルでも使います。

【Raspberry Pi】

```bash
sudo apt update && sudo apt full-upgrade -y
```

```bash
sudo reboot
```

パスワードでの SSH ログインが無効になっているか確認します。

```bash
sudo sshd -T | grep -E "passwordauthentication|pubkeyauthentication"
```

→ `pubkeyauthentication yes` と `passwordauthentication no`

### 任意：Wi-Fi と Bluetooth を止める（有線 LAN で使う場合だけ）

Wi-Fi で接続している場合に実行すると、つながらなくなります。

```bash
printf '\ndtoverlay=disable-wifi\ndtoverlay=disable-bt\n' | sudo tee -a /boot/firmware/config.txt
```

```bash
sudo reboot
```

### 任意：ログをメモリに置く（microSD の消耗対策）

再起動するとログは消えます。

```bash
sudo mkdir -p /etc/systemd/journald.conf.d
```

```bash
printf '[Journal]\nStorage=volatile\nRuntimeMaxUse=32M\n' | sudo tee /etc/systemd/journald.conf.d/volatile.conf
```

```bash
sudo systemctl restart systemd-journald
```

## 1-4. リポジトリと Python を用意する【Raspberry Pi】

```bash
sudo apt install -y git python3-venv python3-pip
```

```bash
git clone https://github.com/bigw00d/raspi-mcp-local-llm.git ~/raspi-mcp && chmod 700 ~/raspi-mcp
```

```bash
python3 -m venv ~/raspi-mcp/.venv
```

```bash
~/raspi-mcp/.venv/bin/pip install -r ~/raspi-mcp/server/requirements.txt
```

MCP Python SDK は **v2** を使います。v1 の `FastMCP` は、v2 では `MCPServer`（`mcp.server.mcpserver`）に変わっています。

## 1-5. 共有フォルダを作る【Raspberry Pi】

```bash
mkdir -p ~/shared && chmod 750 ~/shared
```

```bash
echo "共有フォルダのテストです" > ~/shared/test.txt
```

別の場所にする場合は、systemd のサービスに `Environment=MCP_SHARED_DIR=/path/to/folder` を追加します。

### 任意：Windows から使えるようにする（Samba）

設定例は有線 LAN（`eth0`）用です。Wi-Fi の場合は `interfaces` を `lo wlan0` に変えてください。

```bash
sudo apt install -y samba && sudo cp /etc/samba/smb.conf /etc/samba/smb.conf.orig
```

次のコマンドは、`<LAN_CIDR>` を置き換えてから実行します。ユーザー名は自動で入ります。

```bash
sed -e "s#__USER__#$USER#g" -e "s#__LAN_CIDR__#<LAN_CIDR>#g" ~/raspi-mcp/samba/smb.conf.example | sudo tee /etc/samba/smb.conf > /dev/null
```

```bash
testparm -s
```

```bash
sudo smbpasswd -a $USER
```

```bash
sudo systemctl restart smbd
```

一緒に入る、使わないサービスを止めます（入っていないものはエラーになりますが、問題ありません）。

```bash
for s in nmbd samba-ad-dc winbind; do sudo systemctl disable --now $s; done
```

接続【PC】

```powershell
net use \\<PI_IP>\shared /user:<USER>
```

---

次：[2. Claude から使う](02-claude.md) ／ [3. ローカル LLM から使う](03-local-llm.md)
