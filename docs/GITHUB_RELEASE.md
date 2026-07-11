# GitHub Release Guide

本文档说明如何把项目发布到 GitHub。

## 前置条件

- 已安装 Git
- 已有 GitHub 账号
- 已在 GitHub 创建空仓库，或已安装并登录 GitHub CLI

推荐仓库名：

```text
auto-knowledge-base
```

推荐描述：

```text
Local-first automated knowledge base pipeline for Codex and Obsidian workflows.
```

推荐可见性：

```text
Public
```

## 使用 GitHub CLI 发布

如果已安装并登录 `gh`：

```powershell
gh auth login
gh repo create auto-knowledge-base --public --source=. --remote=origin --push
```

## 手动创建仓库后推送

在 GitHub 网页上创建空仓库后，执行：

```powershell
git remote add origin https://github.com/<your-name>/auto-knowledge-base.git
git branch -M main
git push -u origin main
```

## 创建第一个版本标签

```powershell
git tag -a v0.1.0 -m "Release v0.1.0"
git push origin v0.1.0
```

然后在 GitHub Releases 页面创建 release，内容可使用 `CHANGELOG.md` 中的 `0.1.0` 条目。

## 发布前检查清单

- `LICENSE` 存在
- `README.md` 包含安装、使用、配置和测试说明
- `CONTRIBUTING.md` 存在
- `SECURITY.md` 存在
- `.gitignore` 不提交用户数据和运行时数据
- 测试通过
- GitHub Actions 工作流存在
- 不包含真实私密资料、token、日志或本机路径

## 不要提交的内容

- 真实 `inbox/` 资料
- 真实 `vault/` 笔记
- `state/index.json`
- `state/manifest.json`
- `archive/sources/`
- `logs/`
- `.env`
- API Key 或访问令牌
