#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import argparse
import os

def fix_all_content_errors(text: str) -> str:
    """
    一个多阶段修复函数，用于清理 MinerU 特定的内容错误。
    它按顺序执行两个任务：
    1. 修复字典中定义的“特定”符号腐败错误。
    2. 修复“通用”的 OCR 空白注入错误（合并间隔开的大写字母）。
    """
    
    # --- 任务 1A: 修复特定的、手动的“内容腐败”错误 ---
    # （这是您必须根据审阅结果手动维护的字典）
    CORRECTION_DICT = {
        r'\vec{\Sigma}': '\rightarrow \mathrm{C}',
        # 示例: 如果您发现它把 "ABC" 错转为 "XYZ"，您可以在这里添加：
        # 'XYZ': 'ABC', 
    }
    
    print("    [任务 1A] 正在运行特定内容腐败修复...")
    for error_latex, correct_text in CORRECTION_DICT.items():
        if error_latex in text:
            print(f"        修复: {error_latex} -> {correct_text}")
            text = text.replace(error_latex, correct_text)

    # --- 任务 1B: 修复通用的“空白注入”错误 (缩写词修复) ---
    # 这个错误是 MinerU (及其他OCR工具) 将 "SVC" 识别为 "S V C"。
    # 我们使用一个循环正则表达式来修复它。
    print("    [任务 1B] 正在运行通用缩写词合并...")
    
    # 模式: 查找一个(大写字母)，后跟(一个或多个空格)，再跟一个(大写字母)
    # 例如，在 "S V C" 中, 它会先匹配 "S V"，然后循环再匹配 "V C"。
    pattern = re.compile(r'([A-Z])(\s+)([A-Z])')
    
    # 我们必须循环运行 re.sub，因为 re.sub 不会处理“重叠”的匹配。
    # 循环1: "S V C" -> 匹配 "S V" -> 变为 "SVC"
    # 循环2: "SVC" -> 匹配 "V C" (假设上一步实现错误) 
    # 正确的循环逻辑是：只要模式还能匹配到，就继续替换。
    # 示例: S V C Q T A
    # 循环 1: 匹配 (S V), (C Q), (T A) -> 变为 "SVC QTA" 
    # 循环 2: 匹配 (C Q) (如果边界设置不对)
    
    # 一个更稳健的循环：只要模式还存在，就一直替换
    # 模式 (重定义): 查找 (任意大写字母) + (空格) + (任意大写字母)
    # 我们需要替换 \1\3 (即字母1+字母2，丢弃空格\2)
    acronym_pattern = re.compile(r'([A-Z])\s+([A-Z])')
    
    # 只要文本中还存在 "A B" 这样的模式，就继续循环
    # 循环1: text = "S V C" -> sub 匹配 "S V" -> text = "SV C"
    # 循环2: text = "SV C" -> sub 匹配 "V C" -> text = "SVC"
    # 循环3: text = "SVC" -> search 失败 -> 循环终止。
    while acronym_pattern.search(text):
        text = acronym_pattern.sub(r'\1\2', text)

    print("    ...缩写词合并完成。")
    return text


def process_content_fix_file(input_file: str, output_file: str):
    """
    读取输入文件，运行完整的内容修复流程，并写入输出文件。
    """
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            original_content = f.read()
            
        print(f"成功读取文件 (步骤一): {input_file}")
        
        fixed_content = fix_all_content_errors(original_content)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(fixed_content)
            
        print(f"内容修复完成 (1A 和 1B)！已写入: {output_file}")

    except FileNotFoundError:
        print(f"错误: 输入文件未找到: {input_file}")
    except Exception as e:
        print(f"处理文件时发生错误: {e}")

# --- 主程序入口 ---
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="""步骤一（升级版）：内容修复脚本。
        修复 MinerU 特定的内容错误。
        (1A) 运行一个手动的字典来修复符号腐败 (如 \vec{\sigma})。
        (1B) 运行一个通用的正则表达式循环来修复空白注入 (如 S V C -> SVC)。""",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "input", 
        help="输入的 Markdown 文件名 (来自 MinerU 的原始输出)"
    )
    parser.add_argument(
        "-o", "--output", 
        help="输出的文件名 (可选)。默认为 [input]_step1_fixed.md"
    )
    
    args = parser.parse_args()

    if args.output:
        output_filename = args.output
    else:
        base, ext = os.path.splitext(args.input)
        output_filename = f"{base}_step1_fixed{ext}"

    process_content_fix_file(args.input, output_filename)