#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import re
import argparse
import os

def create_plain_text_version(latex_code: str) -> str:
    """
    一个基于规则的、尽力而为的转换器，将LaTeX数学公式转换为近似的纯文本。
    
    此版本经过结构化优化：
    1. 它会专门查找 \mathrm, \mathbf 等命令。
    2. 它会将其花括号内的内容（如 " S V C "）提取出来，并删除所有内部空格（变为 "SVC"）。
    3. 它会保留这些命令“之间”的空格，从而正确处理 "SVC QTA"。
    """
    
    text = latex_code
    
    # --- 步骤 1 & 2: 替换已知符号 (保持不变) ---
    greek_letters = {
        r'\alpha': 'alpha', r'\beta': 'beta', r'\gamma': 'gamma', r'\delta': 'delta',
        r'\epsilon': 'epsilon', r'\zeta': 'zeta', r'\eta': 'eta', r'\theta': 'theta',
        r'\iota': 'iota', r'\kappa': 'kappa', r'\lambda': 'lambda', r'\mu': 'mu',
        r'\nu': 'nu', r'\xi': 'xi', r'\pi': 'pi', r'\rho': 'rho',
        r'\sigma': 'sigma', r'\tau': 'tau', r'\upsilon': 'upsilon', r'\phi': 'phi',
        r'\chi': 'chi', r'\psi': 'psi', r'\omega': 'omega',
        r'\Gamma': 'Gamma', r'\Delta': 'Delta', r'\Theta': 'Theta', r'\Lambda': 'Lambda',
        r'\Xi': 'Xi', r'\Pi': 'Pi', r'\Sigma': 'Sigma', r'\Upsilon': 'Upsilon',
        r'\Phi': 'Phi', r'\Psi': 'Psi', r'\Omega': 'Omega',
    }
    common_symbols = {
        r'\frac': '/', r'\cdot': '*', r'\times': '*', r'\sum': 'sum',
        r'\int': 'integral', r'\partial': 'partial derivative', r'\sqrt': 'sqrt',
        r'\in': 'in', r'\forall': 'for all', r'\exists': 'exists', r'\leq': '<=',
        r'\geq': '>=', r'\neq': '!=', r'\approx': '~=', r'\equiv': 'equivalent to',
        r'\infty': 'infinity', r'\pm': '+/-', r'\rightarrow': '->',
        r'\Rightarrow': '=>', r'\leftarrow': '<-', r'\Leftarrow': '<=',
        r'\leftrightarrow': '<->', r'\Leftrightarrow': '<=>',
    }

    for key, value in greek_letters.items():
        text = text.replace(key, f" {value} ") 
    for key, value in common_symbols.items():
        text = text.replace(key, f" {value} ")

    # --- 步骤 3: 【全新逻辑】结构化处理格式命令 ---
    # 我们在通用清理之前，专门处理这些命令。
    
    def collapse_content_callback(match: re.Match):
        """
        这是一个回调函数，用于 re.sub。
        它会获取匹配到的内容（如 " S V C "），将其按空格分割，然后用空字符串合并。
        """
        # match.group(1) 是命令 (如 "mathrm")
        # match.group(2) 是花括号内的内容 (如 " S V C ")
        content = match.group(2)
        # 按任何空白分割，然后无空格连接
        collapsed = "".join(content.split())
        return collapsed

    # 定义一个正则表达式，匹配所有常见的“文本/格式化”命令
    # \s* 允许命令和括号间有空格 (如 \mathrm {content})
    format_pattern = re.compile(
        r'\\(mathrm|mathbf|mathcal|mathbb|mathtt|text)\s*\{([\s\S]+?)\}'
    )
    
    # 使用 re.sub 和回调函数，替换所有匹配项
    # 例如："\mathrm { S V C }" 会被回调函数替换为 "SVC"
    # 例如："\mathrm { Q T A }" 会被回调函数替换为 "QTA"
    # 它们之间的空格会被保留
    text = format_pattern.sub(collapse_content_callback, text)


    # --- 步骤 4: 通用清理 (原步骤 4) ---
    # 现在清理所有“剩余”的LaTex语法
    
    # 4a. 移除所有“其他”可能剩余的花括号
    text = re.sub(r'[\{\}]', '', text)
    # 4b. 移除格式化空格
    text = re.sub(r'\\[,:;!\s]', ' ', text)
    # 4c. 移除所有“其他”未知的LaTeX命令（我们的格式命令已处理完毕）
    text = re.sub(r'\\[a-zA-Z]+', '', text)
    # 4d. 移除剩余的转义符
    text = text.replace('\\', '')

    # --- 步骤 5: 最终空格压缩 (原步骤 5) ---
    # 经过步骤3的处理，我们的输入可能是 "SVC   QTA"
    # 这一步会将其标准化为 "SVC QTA"
    text = ' '.join(text.split()).strip()

    # --- 步骤 6 (原优化步骤) 已被删除 ---
    # 我们不再需要那个全局的、过于激进的缩写词合并逻辑。

    return text

# --- (以下的主程序和文件处理部分与之前完全相同) ---

def process_inline_math(match: re.Match) -> str:
    original_latex = match.group(1)
    original_full_match = match.group(0)
    plain_text = create_plain_text_version(original_latex)
    return f"{original_full_match} (Plain text: {plain_text})"

def process_block_math(match: re.Match) -> str:
    original_latex = match.group(1).strip()
    original_full_match = match.group(0)
    plain_text = create_plain_text_version(original_latex)
    return f"{original_full_match}\n(Plain text: {plain_text})\n"

# def augment_markdown_formulas(markdown_text: str) -> str:
#     block_pattern = re.compile(r'\$\$([\s\S]+?)\$\$')
#     inline_pattern = re.compile(r'(?<![\\\S])\$([^\$\n]+?)(?<!\\)\$(?![\S])')

#     processed_text = block_pattern.sub(process_block_math, markdown_text)
#     processed_text = inline_pattern.sub(process_inline_math, processed_text)
    
#     return processed_text

def augment_markdown_formulas(markdown_text: str) -> str:
    # 块级公式：$$ ... $$ 必须独占一行
    block_pattern = re.compile(
        r'^\s*\$\$\s*\n([\s\S]+?)^\s*\$\$\s*$', re.MULTILINE
    )
    # 行内公式
    inline_pattern = re.compile(r'(?<![\\\S])\$([^\$\n]+?)(?<!\\)\$(?![\S])')

    processed_text = block_pattern.sub(process_block_math, markdown_text)
    processed_text = inline_pattern.sub(process_inline_math, processed_text)
    return processed_text

def process_file(input_file: str, output_file: str):
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            original_content = f.read()
        print(f"成功读取文件: {input_file}")
        
        augmented_content = augment_markdown_formulas(original_content)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(augmented_content)
            
        print(f"处理完成！已将扩充后的内容写入: {output_file}")

    except FileNotFoundError:
        print(f"错误: 输入文件未找到: {input_file}")
    except Exception as e:
        print(f"处理文件时发生错误: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="""处理Markdown文件，为LaTeX公式添加纯文本注释以增强RAG检索。
此版本(v3)采用结构化替换，可正确处理 \mathrm{A B C} \mathrm{D E F} 为 "ABC DEF"。""",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("input", help="输入的Markdown文件名")
    parser.add_argument("-o", "--output", help="输出的文件名 (可选)。默认为 [input]_augmented.md")
    
    args = parser.parse_args()

    if args.output:
        output_filename = args.output
    else:
        base, ext = os.path.splitext(args.input)
        output_filename = f"{base}_augmented{ext}"

    process_file(args.input, output_filename)