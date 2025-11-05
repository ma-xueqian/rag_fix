#!/usr/bin/env python3

import re
import os
import sys
import argparse

def inject_parent_context_to_markdown(input_file, output_file):
    """
    (V2 - 递归上下文)
    自动处理Markdown文件，将 *所有* 父章节标题关键词递归注入子章节标题。
    
    例如:
      # 6 电报格式
      ...
      # 6.1 ...
      ...
      # 6.1.1 SITA 电报
      ...
      # 6.1.1.3 收电地址行
      ...
      # 6.1.1.3.1 一般要求
    
    将被转换为:
      ...
      # 6.1.1.3.1 [电报格式][电报种类...][SITA 电报][收电地址行] 一般要求
    """
    
    # 正则表达式匹配: 任意级别的#号, 空格, 数字编号, 空格(可选), 剩余标题
    header_pattern = re.compile(r"^(#+\s*)([\d\.]+)\s*(.*)")

    # context_map 用来存储 *干净的* 标题，供子孙章节查找
    # 格式: {"6": "电报格式", "6.1": "...", "6.1.1": "SITA 电报"}
    context_map = {}
    
    processed_lines = []
    original_lines_buffer = [] # 临时存储所有原始行

    try:
        # --- 第一遍 (Pass 1): 扫描并构建完整的上下文地图 ---
        # 我们必须先完整读取一遍文件，构建起所有编号对应的标题Map
        # 因为子章节 (6.1.1.3) 可能在父章节 (6.1) 被定义之前就出现（虽然不规范，但脚本应能处理）
        # 或者确保我们是按顺序处理的。为简单起见，我们先读所有行。
        
        with open(input_file, 'r', encoding='utf-8') as f:
            original_lines_buffer = f.readlines()

        print("--- 第1遍: 正在构建上下文索引地图... ---")
        for line in original_lines_buffer:
            match = header_pattern.match(line.strip())
            if match:
                number_prefix = match.group(2)
                title_text = match.group(3).strip()
                # 存储干净的标题 (移除可能已存在的方括号注入)
                clean_title = re.sub(r"^\[.*?\]\s*", "", title_text).strip()
                if clean_title: # 仅在标题不为空时更新上下文
                    context_map[number_prefix] = clean_title

        print(f"上下文地图构建完毕。共找到 {len(context_map)} 个带编号的标题。")

        # --- 第二遍 (Pass 2): 处理并注入递归上下文 ---
        print("\n--- 第2遍: 正在注入递归上下文... ---")
        
        for line in original_lines_buffer:
            stripped_line = line.strip()
            match = header_pattern.match(stripped_line)

            if match:
                # 匹配到了一个带数字的标题行
                hash_prefix = match.group(1)   # 例如: "# "
                number_prefix = match.group(2) # 例如: "6.1.1.3.1"
                title_text = match.group(3).strip() # 例如: "一般要求"
                
                # 1. 收集所有父级上下文
                injection_contexts = []
                prefix_parts = number_prefix.split('.') # ['6', '1', '1', '3', '1']
                
                current_check_parts = prefix_parts[:-1] # 从直接父级开始 ['6', '1', '1', '3']

                while len(current_check_parts) > 0:
                    parent_prefix_key = ".".join(current_check_parts) # 例如: "6.1.1.3"
                    
                    if parent_prefix_key in context_map:
                        # 找到了父级标题
                        injection_contexts.append(context_map[parent_prefix_key])
                    
                    # 继续向上查找 (移除最后一个部分)
                    current_check_parts = current_check_parts[:-1] # 下一轮查找 "6.1.1"

                # 2. 格式化并写入
                if injection_contexts:
                    # 此时 injection_contexts 列表中的顺序是 [最近父级, ... , 最远父级]
                    # 例如: ['收电地址行', 'SITA 电报', '电报种类...', '电报格式']
                    
                    # 我们需要将其反转，以得到逻辑正确的顺序 [最远父级 ... 最近父级]
                    full_injection_string = "".join([f"[{title}]" for title in reversed(injection_contexts)])
                    
                    # 使用我们之前存储的干净标题 (clean_title) 作为本行的主标题
                    clean_title_self = context_map.get(number_prefix, title_text) # 获取干净标题
                    
                    new_line = f"{hash_prefix}{number_prefix} {full_injection_string} {clean_title_self}\n"
                    processed_lines.append(new_line)
                    
                    if number_prefix == "6.1.1.3.1": # 打印一个示例
                         print(f"  [注入示例] -> {new_line.strip()}")
                else:
                    # 这是一个顶级数字章节 (例如 "1", "2"), 没有父级, 原样保留
                    processed_lines.append(line)
            else:
                # 这不是带数字编号的标题行 (例如普通文本, 或 # 前言)，原样保留
                processed_lines.append(line)

        # --- 完成: 写入文件 ---
        with open(output_file, 'w', encoding='utf-8') as f:
            f.writelines(processed_lines)
            
        print(f"\n--- 成功 ---")
        print(f"文件处理完毕。已将递归上下文注入并保存到: '{output_file}'")

    except FileNotFoundError:
        print(f"错误：输入文件 '{input_file}' 未找到。", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"处理过程中发生错误: {e}", file=sys.stderr)
        sys.exit(1)

def main():
    # 1. 设置命令行解析器
    parser = argparse.ArgumentParser(
        description="Markdown预处理器(V2): 为RAG知识库自动递归注入 *所有* 父章节标题上下文。",
        epilog="示例: python mdprocess.py full.md -o processed.md"
    )
    
    # 2. 添加位置参数 (必须提供)
    parser.add_argument(
        "input_file", 
        metavar="INPUT_FILE",
        help="要处理的原始Markdown (.md) 文件的路径。"
    )
    
    # 3. 添加可选参数 (-o / --output)
    parser.add_argument(
        "-o", "--output",
        dest="output_file",
        help="处理后输出文件的路径。如果未提供, 默认在原始文件名后添加 '_processed'。"
    )
    
    # 4. 解析参数
    args = parser.parse_args()
    
    input_path = args.input_file
    output_path = args.output_file

    # 5. 检查输入文件是否存在
    if not os.path.exists(input_path):
        print(f"错误: 输入文件未找到: {input_path}", file=sys.stderr)
        sys.exit(1)
        
    # 6. 如果未指定输出路径，则自动生成默认路径
    if output_path is None:
        base_name, ext = os.path.splitext(input_path)
        output_path = f"{base_name}_processed{ext}"
        print(f"未指定输出文件。将使用默认输出: {output_path}")

    # 7. 安全检查：防止输入和输出是同一个文件
    if os.path.abspath(input_path) == os.path.abspath(output_path):
        print("错误: 输入文件和输出文件路径相同。请指定一个不同的输出文件名。", file=sys.stderr)
        sys.exit(1)

    # 8. 执行核心处理函数
    inject_parent_context_to_markdown(input_path, output_path)

# --- 脚本主入口 ---
if __name__ == "__main__":
    main()