# 排障 07 · 证书过期

## 现象

HTTPS 访问提示 `certificate has expired`；浏览器/curl 报 `SSL certificate problem: certificate has expired`；内部服务互调 TLS 握手失败。

## 定位命令

```bash
# 通用（有 openssl 的机器）
echo | openssl s_client -connect 127.0.0.1:443 -servername lab.internal 2>/dev/null | openssl x509 -noout -dates -subject
# 站点侧（本资料站为纯 HTTP 静态站，无证书；如有反代再看）
curl -vk https://127.0.0.1:443/ 2>&1 | grep -i -E "expire|subject|issuer"
```

> 本实训室边界：资料站与 host1-web 均为 HTTP（8081 / 8123），**不签发证书**；本页为通用流程文档化，OpenSSL 命令可复跑。

## 根因

- 自签证书默认 90 天/365 天过期；续期任务未跑；系统时间漂移（见 `06-time-drift.md`）误判过期。

## 恢复

```bash
# 自签续期（示例）
openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout lab.key -out lab.crt -subj "/CN=lab.internal"
# 重载反代（如 nginx）
nginx -t && nginx -s reload
```

## 验证

```text
openssl x509 -noout -enddate -in lab.crt → notAfter 在未来 ≥ 30 天
curl -sI http://127.0.0.1:8081/ → HTTP/1.0 200 OK, Server: lab-web（无证书场景）
```