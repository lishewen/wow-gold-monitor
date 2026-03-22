#!/usr/bin/env python3
"""
魔兽世界金币监控 - 每日收支分析脚本
用法：python3 wow-gold-analysis.py [数据文件路径] [昨天数据文件路径]
"""

import re
import sys
from datetime import datetime
from pathlib import Path

def read_file(path):
    """读取文件内容"""
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read(), None
    except Exception as e:
        return None, str(e)

def parse_gold_data(content):
    """解析金币数据（支持 WoW SavedVariables 格式）"""
    data = {
        'warband_gold': 0,
        'characters': {}
    }
    
    lines = content.split('\n')
    current_section = None  # 'warbandBank' or 'characters'
    current_char = None
    brace_depth = 0
    warband_gold_found = False
    
    for line in lines:
        stripped = line.strip()
        
        # 检测 section
        if '["warbandBank"]' in stripped:
            current_section = 'warbandBank'
            warband_gold_found = False
            continue
        
        if '["characters"]' in stripped:
            current_section = 'characters'
            continue
        
        # 在 warbandBank 部分查找 gold
        if current_section == 'warbandBank' and not warband_gold_found:
            match = re.search(r'\["gold"\]\s*=\s*(\d+)', stripped)
            if match:
                data['warband_gold'] = int(match.group(1))
                warband_gold_found = True
        
        # 在 characters 部分查找角色
        if current_section == 'characters':
            # 查找角色名（格式：["角色名 - 服务器"] = {）
            char_match = re.search(r'\["([^"\[\]]+)"\]\s*=\s*\{', stripped)
            if char_match and '-' in char_match.group(1):
                current_char = char_match.group(1)
                data['characters'][current_char] = {
                    'bagGold': 0,
                    'totalGold': 0,
                    'dailyChange': 0
                }
            
            # 查找角色数据（不管 current_char，直接匹配所有）
            # 查找最近的字符键
            if '["bagGold"]' in stripped:
                # 向前查找最近的字符名
                for char_name in reversed(list(data['characters'].keys())):
                    data['characters'][char_name]['bagGold'] = int(re.search(r'(\d+)', stripped).group(1))
                    break
            elif '["totalGold"]' in stripped:
                for char_name in reversed(list(data['characters'].keys())):
                    data['characters'][char_name]['totalGold'] = int(re.search(r'(\d+)', stripped).group(1))
                    break
            elif '["dailyChange"]' in stripped:
                for char_name in reversed(list(data['characters'].keys())):
                    data['characters'][char_name]['dailyChange'] = int(re.search(r'(-?\d+)', stripped).group(1))
                    break
    
    return data

def format_gold(copper):
    """格式化金币显示"""
    if copper is None:
        copper = 0
    gold = copper // 10000
    silver = (copper % 10000) // 100
    copper_remainder = copper % 100
    
    if gold >= 10000:
        return f"{gold:,} 金{silver} 银{copper_remainder} 铜"
    else:
        return f"{gold} 金{silver} 银{copper_remainder} 铜"

def generate_report(data, yesterday_data=None, output_file=None):
    """生成报告"""
    lines = []
    
    # 计算总和
    total_bag_gold = sum(c['bagGold'] for c in data['characters'].values())
    
    # 报告头
    today = datetime.now().strftime('%Y-%m-%d')
    now = datetime.now().strftime('%Y-%m-%d %H:%M GMT+8')
    
    lines.append("# 魔兽世界金币监控 - 每日收支分析报告")
    lines.append("")
    lines.append(f"**报告日期：** {today}")
    lines.append(f"**生成时间：** {now}")
    lines.append(f"**数据版本：** 1.0.10")
    lines.append("")
    lines.append("---")
    lines.append("")
    
    # 总览
    lines.append("## 📊 总览")
    lines.append("")
    lines.append("| 项目 | 金币数 |")
    lines.append("|------|--------|")
    lines.append(f"| **战团银行** | {format_gold(data['warband_gold'])} |")
    lines.append(f"| **所有角色背包总计** | {format_gold(total_bag_gold)} |")
    lines.append(f"| **角色数量** | {len(data['characters'])} 个 |")
    lines.append("")
    
    # 如果有昨天的数据，计算变化
    if yesterday_data:
        yesterday_total = sum(c['bagGold'] for c in yesterday_data['characters'].values())
        warband_change = data['warband_gold'] - yesterday_data['warband_gold']
        total_change = total_bag_gold - yesterday_total
        
        lines.append("### 24 小时变化")
        lines.append("")
        lines.append("| 项目 | 变化 |")
        lines.append("|------|------|")
        warband_change_str = f"+{format_gold(warband_change)}" if warband_change > 0 else format_gold(warband_change)
        total_change_str = f"+{format_gold(total_change)}" if total_change > 0 else format_gold(total_change)
        lines.append(f"| **战团银行** | {warband_change_str} |")
        lines.append(f"| **角色背包总计** | {total_change_str} |")
        lines.append("")
    
    # 角色排行
    lines.append("## 💰 角色金币排行")
    lines.append("")
    lines.append("| 排名 | 角色 | 服务器 | 背包金币 | 日变化 |")
    lines.append("|------|------|--------|----------|--------|")
    
    # 排序角色
    sorted_chars = sorted(data['characters'].items(), key=lambda x: x[1]['bagGold'], reverse=True)
    
    for i, (char_key, char_data) in enumerate(sorted_chars, 1):
        match = re.match(r'([^-]+)-(.+)', char_key)
        if match:
            name, realm = match.groups()
        else:
            name, realm = char_key, "未知"
        
        change = char_data['dailyChange']
        if change > 0:
            change_str = f"+{format_gold(change)}"
        elif change < 0:
            change_str = f"-{format_gold(abs(change))}"
        else:
            change_str = "0"
        
        lines.append(f"| {i} | {name} | {realm} | {format_gold(char_data['bagGold'])} | {change_str} |")
    
    lines.append("")
    
    # 服务器分布
    lines.append("## 📈 服务器分布")
    lines.append("")
    lines.append("| 服务器 | 角色数 | 金币总计 |")
    lines.append("|--------|--------|----------|")
    
    realms = {}
    for char_key, char_data in data['characters'].items():
        match = re.match(r'([^-]+)-(.+)', char_key)
        if match:
            realm = match.group(2)
            if realm not in realms:
                realms[realm] = {'count': 0, 'total': 0}
            realms[realm]['count'] += 1
            realms[realm]['total'] += char_data['bagGold']
    
    for realm, realm_data in sorted(realms.items()):
        lines.append(f"| {realm} | {realm_data['count']} | {format_gold(realm_data['total'])} |")
    
    lines.append("")
    
    # 战团银行
    lines.append("## 🏦 战团银行")
    lines.append("")
    lines.append(f"- **金额：** {format_gold(data['warband_gold'])}")
    lines.append(f"- **共享角色数：** {len(data['characters'])} 个")
    lines.append("")
    
    # 备注
    lines.append("## 📝 备注")
    lines.append("")
    lines.append("- 数据来源于 `/Volumes/SSD/Game/wow/SavedVariables/GoldMonitor.lua`")
    lines.append("- 12.0 版本无法获取个人银行金币，仅显示背包金币")
    lines.append("- 战团银行金币为全战网共享，不重复计算")
    if yesterday_data:
        lines.append("- 日变化基于昨天的数据对比")
    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append("*报告由 小龙虾 自动生成*")
    
    # 输出
    report_content = "\n".join(lines)
    
    if output_file:
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(report_content)
        print(f"报告已保存：{output_file}")
    else:
        print(report_content)
    
    return report_content

def main():
    data_file = sys.argv[1] if len(sys.argv) > 1 else "/Volumes/SSD/Game/wow/SavedVariables/GoldMonitor.lua"
    yesterday_file = sys.argv[2] if len(sys.argv) > 2 else None
    output_file = sys.argv[3] if len(sys.argv) > 3 else None
    
    # 如果没有指定输出文件，生成默认路径
    if not output_file:
        today = datetime.now().strftime('%Y-%m-%d')
        output_file = f"/Volumes/SSD/Files/reports/wow-gold-daily-{today}.md"
    
    print(f"正在读取数据文件：{data_file}")
    
    content, err = read_file(data_file)
    if not content:
        print(f"错误：{err}")
        sys.exit(1)
    
    data = parse_gold_data(content)
    print(f"解析成功：{len(data['characters'])} 个角色")
    print(f"战团银行：{data['warband_gold']} 铜")
    
    # 读取昨天的数据（如果有）
    yesterday_data = None
    if yesterday_file and Path(yesterday_file).exists():
        print(f"正在读取昨天数据：{yesterday_file}")
        yesterday_content, _ = read_file(yesterday_file)
        if yesterday_content:
            yesterday_data = parse_gold_data(yesterday_content)
            print(f"昨天数据：{len(yesterday_data['characters'])} 个角色")
    
    # 生成报告
    generate_report(data, yesterday_data, output_file)

if __name__ == '__main__':
    main()
