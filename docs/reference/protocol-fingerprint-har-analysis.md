# HAR 离线摘要

此路径由模块说明引用。离线工具从已有 HAR 读取请求条目，把摘要写入 `--output` 指定的 JSON 文件。字段和参数以[分析工具](../../tools/diagnostics/analyze_har_protocol.py)为准。

在项目根目录执行 `python tools/diagnostics/analyze_har_protocol.py <私有HAR路径> --output logs/run/diagnostics/protocol-har-summary.json`。原始 HAR 和摘要留在私有日志目录；摘要仍可能包含 URL、请求头，分享前须脱敏。

既有抓包的分析记录保存在 Git 版本 `25bfc30d` 的本文件，适用于当时的样本。
