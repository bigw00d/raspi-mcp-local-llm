# raspi-mcp-local-llm

Raspberry Pi で自作の MCP サーバーを動かし、**クラウドの AI（Claude）** と **ローカル LLM（AnythingLLM ＋ Ollama）** の両方から、同じツールを使うための構成と手順です。

サンプルのツールは、Raspberry Pi の共有フォルダにあるテキストファイルの一覧表示と読み取りです。`server/tools.py` に追加すれば、どちらの AI からも使えます。

## 特徴

- **入口を分離**：Claude 用（インターネット経由・OAuth あり）と LAN 専用（SSH トンネル経由）は別のサービスで、片方を止めてももう片方は動く
- **LAN 専用側はインターネットに出ない**：Raspberry Pi でも PC でも `127.0.0.1` だけで待ち受け、間は SSH で暗号化する
- **トンネル専用の SSH 鍵**：できるのは `127.0.0.1:8001` への転送だけ。シェル、ほかのポート、Unix ソケットへの転送は使えない（付属の sshd の設定が必要）
- **共有フォルダの外は読めない**：`../` やシンボリックリンクによる参照をサーバー側で拒否する
- **切れても自動で復帰**：トンネルは自動再接続し、Raspberry Pi を再起動してもクライアント側の操作は要らない

## 構成

```mermaid
flowchart LR
  subgraph PC["LLM PC（Windows）"]
    A["AnythingLLM<br/>@agent"] --- O["Ollama<br/>127.0.0.1:11434"]
    A -->|"http://127.0.0.1:8001/mcp"| T["SSH トンネル<br/>自動再接続"]
  end
  subgraph PI["Raspberry Pi"]
    L["server_lan.py<br/>127.0.0.1:8001<br/>OAuth なし"]
    S["server.py<br/>127.0.0.1:8000<br/>OAuth あり"]
    K["tools.py<br/>共通ツール"]
    F[("共有フォルダ")]
    L --> K
    S --> K
    K --> F
  end
  T ==>|"SSH（LAN 内）"| L
  C["Claude アプリ"] -->|HTTPS| N["Tailscale Funnel<br/>443 → 8000"]
  N --> S
```

| | Claude 用 | LAN 専用 |
|---|---|---|
| systemd サービス | `raspi-mcp` | `raspi-mcp-lan` |
| 待ち受け | `127.0.0.1:8000` | `127.0.0.1:8001` |
| 入口 | Tailscale Funnel | SSH トンネル |
| 認証 | OAuth（PKCE ＋ パスワード画面） | SSH 鍵（用途を制限） |

**どちらか片方だけでも使えます。** ローカル LLM だけで使うなら、手順 2 は不要です。

## 手順

| # | ドキュメント | 内容 | 必要な人 |
|---|---|---|---|
| 1 | [Raspberry Pi の準備](docs/01-raspberry-pi.md) | OS、SSH、共有フォルダ、Python | 全員 |
| 2 | [Claude から使う](docs/02-claude.md) | OAuth、Tailscale Funnel、カスタムコネクタ | Claude で使う人 |
| 3 | [ローカル LLM から使う](docs/03-local-llm.md) | LAN 専用サーバー、SSH トンネル、AnythingLLM | ローカル LLM で使う人 |
| 4 | [運用とトラブルシューティング](docs/04-operations.md) | コマンド、切り分け、つまずいた点 | 全員 |
| 5 | [セキュリティ](docs/05-security.md) | 想定する脅威、対策、限界 | **公開する前に必読** |

## 置き換える値

ドキュメントのコマンドにある `<...>` と、設定ファイルにある `__...__` は、自分の環境の値に置き換えてください。

| ドキュメント | 設定ファイル | 意味 | 例 |
|---|---|---|---|
| `<USER>` | `__USER__` | Raspberry Pi のユーザー名 | `pi-user` |
| `<PI_IP>` | `__PI_IP__` | Raspberry Pi の LAN の IP アドレス | `192.168.1.50` |
| `<LAN_CIDR>` | `__LAN_CIDR__` | 家庭内 LAN の範囲 | `192.168.1.0/24` |
| `<PUBLIC_HOST>` | `__PUBLIC_HOST__` | Funnel の公開ホスト名 | `raspi-mcp.<tailnet>.ts.net` |

Raspberry Pi のホスト名とサービス名は `raspi-mcp`、リポジトリの置き場所は `~/raspi-mcp` を前提にしています。

## 動作を確認した環境

| 項目 | 内容 |
|---|---|
| Raspberry Pi | Raspberry Pi 4 Model B（4GB）、有線 LAN |
| OS | Raspberry Pi OS Lite 64-bit（Debian 13 trixie ベース） |
| Python / SDK | Python 3.13、MCP Python SDK 2.3.0 |
| LLM PC | Windows 11、Windows PowerShell 5.1、OpenSSH クライアント |
| ローカル LLM | AnythingLLM Desktop 1.10.0、Ollama |

このリポジトリは、実際に動かしている環境から個人の設定を取り除き、名前や置き場所を一般的なものに変えたものです。変更後の `server/` と `scripts/` は Linux 上で動作を確認していますが、`windows/` のスクリプトの変更部分と、手順全体をこの名前のまま最初から通すことは未確認です。

## ファイル構成

```
server/    MCP サーバー（tools.py が共通ツール）
systemd/   サービスの定義
samba/     共有フォルダの設定例
sshd/      SSH サーバーの追加設定
scripts/   Raspberry Pi で使うスクリプト（鍵の登録、動作確認）
windows/   SSH トンネルと AnythingLLM の設定
tests/     ツールのテスト
docs/      手順書
```

## ツールを追加する

1. `server/tools.py` に関数を書く（docstring が、AI に見えるツールの説明になる）
2. 同じファイルの `register_tools()` に `mcp.tool()(関数名)` を追加する
3. テストを実行する

   ```bash
   cd ~/raspi-mcp
   .venv/bin/pip install -r tests/requirements.txt
   .venv/bin/python -m pytest
   ```

4. 両方のサービスを再起動する（使っていないほうは省く）

   ```bash
   sudo systemctl restart raspi-mcp raspi-mcp-lan
   ```

書き込みや機器の操作をするツールを足す前に、[セキュリティ](docs/05-security.md)を読んでください。

## ライセンス

[MIT License](LICENSE)
