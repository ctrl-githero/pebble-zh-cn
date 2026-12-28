# Pebble 简体中文语言包 · CLM

Pebble Time 2（emery/obelix，200×228，202 PPI）简体中文语言包，CaliperMan（CLM）维护。
安装后语言名显示 **CLM简体中文**，文件名统一带 CLM 标记，便于辨认来源。

当前版本：**v13.5**（2026-12-28，上报版本对齐官方 manifest v9，防 App 自动顶掉；装机大半天未被顶掉）

支持作者：[Ko-fi · CaliperMan](https://ko-fi.com/caliperman)

## 设计取向

在信息完整与笔画观感之间取中间值：

- 字号梯度克制（13/15/18/22 四档粗细配对 + 26px 真大字），每行装字多、不溢出不吞字
- 思源黑体 Regular/Bold 重渲染，笔画均匀、粗细配对
- 正文 advance 收至 17，防天气卡片等固定宽文本框吞字
- 汉字覆盖 9,867 + ASCII 95 + 标点/希腊/西里尔，共 10,827 字形
- 中文基线沿用 v12 约定：底边低于拉丁基线 1–3px，避开菜单单元格顶部裁剪线

## 结构

- `src/` 构建脚本（build_v13_1.py … build_v13_5.py）
- `releases/` 各版本 .pbl
- `docs/` 三家对比报告、模拟图、模拟器截图、标尺网格自查图

## 二进制文件说明

GitHub 连接器 snapshot 推送只支持 UTF-8 文本，不支持二进制。因此本仓库线上只存源码与文档；
`.pbl`（v13 / v13.1 / v13.2 / CLM-v13.3 / CLM-v13.4 / CLM-v13.5）与 PNG 截图在本地归档
`~/workspace/pebble-zh-cn/releases/`、`docs/`，另同步 NAS `zh-test/`。
补传方式：GitHub 网页 Upload files 拖拽上传（单文件 <25MB），或作为 Release 资产上传。

## 维护规矩

- 每版一个 commit，写清改动、原因、真机反馈
- 版本打 tag，Release 附 pbl + 截图 + 未验证项
- 不覆盖旧版文件，不 force push
- 发布渠道逐步审批：GitHub ≠ Pebble Store ≠ 其他渠道

## 致谢 / 引用参考

- **思源黑体 / Noto Sans CJK SC**（Adobe + Google）：字形源，SIL Open Font License 1.1，见 LICENSE
- **Ricky Xu**（[rickyxu83/pebble-zh-cn-notosans](https://github.com/rickyxu83/pebble-zh-cn-notosans)）：
  字号梯度、粗细配对、valign 与非汉字字符集参考；天气日期吞字问题源自给 Ricky 的 Issue #2；
  v13.5 防 App 自动顶掉的版本对齐修法源自 Ricky v12 的排查
- **Jay（CaliperMan）v12 包**：汉字覆盖 9,867、翻译 955 条、防溢出字号思路、基线约定
- **DEUSAW 汉化包**：三家对比参考，未采用其字形

## 安装提示

- 先删旧语言包再装新包，别覆盖装（覆盖装可能 NACK / 占新槽位）
- `Project-Id-Version` 必须是纯数字，否则固件解析失败、整包降级为纯字体包（App 显示「未知」）
- `Project-Id-Version` 须与官方 zh_CN manifest 版本一致（当前 9），不一致会被 App 自动顶掉换回官方包
