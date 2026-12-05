# 电脑状态插件 (ComputerStatusPlugin)

获取电脑系统状态信息，包括CPU、内存、磁盘、网络等。

## 命令

| 命令 | 说明 |
|------|------|
| `/status` | 查看完整状态 |
| `/status cpu` | CPU信息 |
| `/status mem` | 内存信息 |
| `/status disk` | 磁盘信息 |
| `/status net` | 网络信息 |
| `/status sys` | 系统信息 |
| `/status time` | 时间信息 |

## 依赖

需安装 `psutil`：
```bash
pip install psutil
```