# 2. Claude から使う

Claude のカスタムコネクタから使うため、サーバーを**インターネットに公開**します。ローカル LLM だけで使う場合は、この手順を飛ばしてください。

公開する前に、[セキュリティ](05-security.md)を読んでください。**認証の確認（2-4）を済ませてから公開（2-5）します。**

## 2-1. Tailscale を入れる【Raspberry Pi】

OS が Debian 13（trixie）以外の場合は、[Tailscale の公式手順](https://tailscale.com/download/linux)に従ってください。

```bash
curl -fsSL https://pkgs.tailscale.com/stable/debian/trixie.noarmor.gpg | sudo tee /usr/share/keyrings/tailscale-archive-keyring.gpg > /dev/null
```

```bash
curl -fsSL https://pkgs.tailscale.com/stable/debian/trixie.tailscale-keyring.list | sudo tee /etc/apt/sources.list.d/tailscale.list
```

```bash
sudo apt update && sudo apt install -y tailscale
```

```bash
sudo tailscale up
```

表示された URL を PC のブラウザで開いてログインします。そのあと Tailscale の管理画面で、この機器の「Disable key expiry」を選びます（期限切れで外れるのを防ぐため）。

```bash
tailscale status --json | python3 -c 'import json, sys; print(json.load(sys.stdin)["Self"]["DNSName"].rstrip("."))'
```

→ 表示された名前が `<PUBLIC_HOST>` です。

## 2-2. ログイン用のパスワードを作る【Raspberry Pi】

```bash
cd ~/raspi-mcp/server && ../.venv/bin/python setup_secrets.py
```

12文字以上のパスワードを決めます。表示される **OAuth Client ID** は、2-6 で使うので控えておきます。

`secrets.env` には Client ID とパスワードのハッシュが入ります。**コミットや共有をしないでください**（`.gitignore` で除外済み）。

## 2-3. サービスを登録する【Raspberry Pi】

```bash
mkdir -p -m 700 ~/raspi-mcp/server/state
```

次のコマンドは、`<PUBLIC_HOST>` を置き換えてから実行します。

```bash
sed -e "s#__USER__#$USER#g" -e "s#__PUBLIC_HOST__#<PUBLIC_HOST>#g" ~/raspi-mcp/systemd/raspi-mcp.service | sudo tee /etc/systemd/system/raspi-mcp.service
```

```bash
sudo systemctl daemon-reload
```

```bash
sudo systemctl enable --now raspi-mcp
```

## 2-4. 認証を確認する【Raspberry Pi】

```bash
curl -s -o /dev/null -w "%{http_code}\n" -X POST http://127.0.0.1:8000/mcp
```

→ **`401`** なら OK です。それ以外なら、公開せずに原因を調べます。

```bash
curl -s http://127.0.0.1:8000/.well-known/oauth-authorization-server; echo
```

→ `issuer` が `https://<PUBLIC_HOST>` なら OK です。

## 2-5. Tailscale Funnel で公開する【Raspberry Pi】

```bash
sudo tailscale funnel --bg 8000
```

初回は、表示された URL を開いて Funnel を許可し、もう一度実行します。

```bash
tailscale funnel status
```

→ 転送先が `http://127.0.0.1:8000` だけなら OK です。

公開をやめるとき：

```bash
sudo tailscale funnel --https=443 off
```

## 2-6. Claude に登録する【Claude のデスクトップアプリまたは Web】

設定のコネクタ画面で、カスタムコネクタを追加します（画面の名称は変わることがあります）。

| 項目 | 入力 |
|---|---|
| サーバー URL | `https://<PUBLIC_HOST>/mcp` |
| 認証 | OAuth（独自の OAuth クライアント） |
| クライアント ID | 2-2 で控えた ID |
| クライアントシークレット | **空欄** |

「接続」を押し、開いたログイン画面で 2-2 のパスワードを入力します。

確認として、Claude に「共有フォルダの test.txt を読んで」と頼みます。

## 認証の仕組み

- 登録済みのクライアントは1つだけ（公開クライアント・PKCE）。動的クライアント登録は無効
- 戻り先は Claude の2つの URL だけ
- パスワードを5回間違えると、15分間ロック（すぐに解除するには `sudo systemctl restart raspi-mcp`）
- アクセストークンは1時間、リフレッシュトークンは30日（使うたびに入れ替え）。保存するのは SHA-256 のハッシュだけ

パスワードを変えるときは `setup_secrets.py --force` を実行し、サービスを再起動します。Client ID も変わるので、コネクタを登録し直してください。**発行済みのトークンも無効にする**には、次を実行します。

```bash
sudo systemctl stop raspi-mcp && rm -f ~/raspi-mcp/server/state/tokens.json && sudo systemctl start raspi-mcp
```

---

次：[3. ローカル LLM から使う](03-local-llm.md) ／ [4. 運用とトラブルシューティング](04-operations.md)
