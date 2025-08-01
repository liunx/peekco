import re
import sys

def replace_macro_with_null(code, macro_name, param_count, replace_pos):
    """
    通用宏替换函数，将指定宏的特定参数替换为(type)_null_
    :param code: 原始代码
    :param macro_name: 要匹配的宏名(如container_of/list_entry)
    :param param_count: 宏的参数总数
    :param replace_pos: 要替换的参数位置(从0开始)
    """
    # 构建正则表达式模式
    param_pattern = r'\s*([^,]+)\s*'
    pattern = rf'{macro_name}\s*\(\s*' + (param_pattern + r',\s*') * (param_count - 1) + param_pattern + r'\s*\)'
    
    def repl(match):
        groups = list(match.groups())
        # 只替换指定位置的参数
        groups[replace_pos] = f'({groups[replace_pos]})_null_'
        return f'{macro_name}(' + ', '.join(groups) + ')'

    return re.sub(pattern, repl, code, flags=re.DOTALL)

def replace_keyword_with_null(code, macro_name, param_count, replace_pos):
    """
    通用宏替换函数，将指定宏的特定参数替换为(type)_null_
    :param code: 原始代码
    :param macro_name: 要匹配的宏名(如container_of/list_entry)
    :param param_count: 宏的参数总数
    :param replace_pos: 要替换的参数位置(从0开始)
    """
    # 构建正则表达式模式
    param_pattern = r'\s*([^,]+)\s*'
    pattern = rf'{macro_name}\s*\(\s*' + (param_pattern + r',\s*') * (param_count - 1) + param_pattern + r'\s*\)'
    
    def repl(match):
        groups = list(match.groups())
        # 只替换指定位置的参数
        groups[replace_pos] = f'({groups[replace_pos]})_null_'
        return f'/*{macro_name}*/_call_(' + ', '.join(groups) + ')'

    return re.sub(pattern, repl, code, flags=re.DOTALL)

def replace_static_macros(code):
    """将 static DEFINE_XXX 和 static LIST_XXX 替换为 /*static*/ DEFINE_XXX 和 /*static*/ LIST_XXX"""
    pattern = r'static\s+(DEFINE_\w+|LIST_\w+|DECLARE_\w+|BLOCKING_\w+|RADIX_\w+|DEVICE_ATT\w+)'
    def repl(match):
        macro = match.group(1)
        return f'/*static*/ {macro}'
    
    return re.sub(pattern, repl, code)

def replace_syscall(code):
    pattern = r'^(SYSCALL_DEF\w+|COMPAT_SYSCALL_DEF\w+|BPF_CALL\w+)'
    def repl(match):
        macro = match.group(1)
        return f'_null_ {macro}'
    
    return re.sub(pattern, repl, code, flags=re.MULTILINE)

def replace_module_param_null(code):
    """将 module_param(name, type, perm) 替换为 module_param(name, (type)_null_, perm)"""
    # 改进正则表达式以处理类型参数中的复杂情况（如带空格的类型）
    pattern = r'module_param\s*\(\s*(\w+)\s*,\s*([^,)]+)\s*,\s*(\d+)\s*\)'
    def repl(match):
        name = match.group(1)
        type = match.group(2).strip()  # 去除可能存在的空格
        perm = match.group(3)
        return f'module_param({name}, ({type})_null_, {perm})'
    
    # 添加 DOTALL 标志处理跨行情况
    return re.sub(pattern, repl, code, flags=re.DOTALL)

def comment_gnu_attributes(code):
    """将 __read_mostly, __visible 等属性注释为 /*xxx*/ 形式"""
    attributes = [
        'noinline',
        'notrace',
        'noinstr',
        'noinline_for_stack',
        'nokprobe_inline',
        'asmlinkage',
        'const_debug',
        '__private',
        '__read_mostly',
        '__ro_after_init',
        '__visible',
        '__weak',
        '__always_inline',
        '__always_unused',
        '__init_or_module',
        '__initdata_or_module',
        '__init_thread_info',
        '__initconst',
        '__initdata',
        '__init',
        '__exit',
        '__cold',
        '____cacheline_aligned_in_smp',
        '__cacheline_aligned_in_smp',
        '____cacheline_aligned',
        '__cacheline_aligned',
        '__percpu',
        '__rcu',
        '__latent_entropy',
        '__ref',
        '__user',
        '__noclone',
        '__randomize_layout',
        '__noreturn',
        '__maybe_unused',
        '__force',
        '__cpumask_var_read_mostly',
        '__sched',
        '__nosavedata',
        '__packed',
        '__must_check',
        '__cpuidle',
        '__iomem',
        '__net_initdata',
        '__net_init',
        '__net_exit',
        '__fix_address',
        'INDIRECT_CALLABLE_SCOPE',
        '__no_sanitize_address',
        '__page_aligned_bss',
        '__no_kcsan',
    ]
    pattern = r'\b(' + '|'.join(attributes) + r')\b'

    def repl(match):
        attr = match.group(0)
        return f'/*{attr}*/'

    # 处理跨行属性和前后空格
    return re.sub(pattern, repl, code, flags=re.DOTALL)

def comment_lock_attributes(code):
    """将 __releases(xxx) 和 __acquires(xxx) 注释为 /*__releases(xxx)*/ 形式"""
    pattern = r'(__releases|__acquires|__printf|__must_hold|__aligned|__attribute__)\s*\(([^)]+)\)'

    def repl(match):
        attr_type = match.group(1)  # __releases 或 __acquires
        param = match.group(2)     # 括号内的参数
        return f'/*{attr_type}({param})*/'

    # 处理跨行情况
    return re.sub(pattern, repl, code, flags=re.DOTALL)

def replace_each_macros(code):
    """将 xxx_each_xxx(param1) 替换为 xxx_each_xxx(param1, _null_) 形式"""
    # FIXME: \w+_walk_\w+ also need take care
    pattern = r'(\w+_each_\w+|\w+_foreach)\s*\(\s*([^)]+)\s*\)'

    def repl(match):
        macro_name = match.group(1)
        param = match.group(2)
        return f'{macro_name}({param}, _null_)'

    return re.sub(pattern, repl, code, flags=re.DOTALL)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("请提供要处理的C代码文件路径。")
        sys.exit(1)

    file_path = sys.argv[1]

    with open(file_path, 'r', encoding='utf-8') as f:
        original_code = f.read()

    # 替换container_of(ptr, type, member)的第二个参数
    modified_code = replace_macro_with_null(original_code, 'container_of', 3, 1)
    # 替换list_entry(ptr, type, member)的第二个参数
    modified_code = replace_macro_with_null(modified_code, 'list_entry_rcu', 3, 1)
    modified_code = replace_macro_with_null(modified_code, 'list_first_or_null_rcu', 3, 1)
    modified_code = replace_macro_with_null(modified_code, 'list_first_entry', 3, 1)
    modified_code = replace_macro_with_null(modified_code, 'list_last_entry', 3, 1)
    modified_code = replace_macro_with_null(modified_code, 'list_entry', 3, 1)
    modified_code = replace_macro_with_null(modified_code, 'hlist_entry_safe', 3, 1)
    modified_code = replace_macro_with_null(modified_code, 'list_first_entry_or_null', 3, 1)
    modified_code = replace_macro_with_null(modified_code, 'DEFINE_PER_CPU', 2, 0)
    modified_code = replace_macro_with_null(modified_code, 'DECLARE_PER_CPU', 2, 0)
    modified_code = replace_macro_with_null(modified_code, 'DEFINE_PER_CPU_ALIGNED', 2, 0)
    modified_code = replace_macro_with_null(modified_code, 'DEFINE_PER_CPU_SHARED_ALIGNED', 2, 0)
    modified_code = replace_macro_with_null(modified_code, 'STANDARD_PARAM_DEF', 4, 1)
    modified_code = replace_macro_with_null(modified_code, 'sizeof_field', 2, 0)
    modified_code = replace_macro_with_null(modified_code, 'offsetofend', 2, 0)
    modified_code = replace_macro_with_null(modified_code, 'alloc_percpu_gfp', 2, 0)
    modified_code = replace_macro_with_null(modified_code, 'DEFINE_FIELD', 4, 0)
    modified_code = replace_macro_with_null(modified_code, 'min_t', 3, 0)
    modified_code = replace_macro_with_null(modified_code, 'max_t', 3, 0)
    modified_code = replace_macro_with_null(modified_code, 'rb_entry', 3, 1)
    modified_code = replace_macro_with_null(modified_code, 'OPT_HDR', 3, 0)
    modified_code = replace_macro_with_null(modified_code, 'SKB_EXT_CHUNKSIZEOF', 1, 0)
    modified_code = replace_macro_with_null(modified_code, 'netdev_alloc_pcpu_stats', 1, 0)
    modified_code = replace_macro_with_null(modified_code, 'BPF_FIELD_SIZEOF', 2, 0)
    modified_code = replace_macro_with_null(modified_code, 'SOCK_ADDR_LOAD_OR_STORE_NESTED_FIELD_SIZE_OFF', 6, 0)
    modified_code = replace_macro_with_null(modified_code, 'SOCK_ADDR_LOAD_OR_STORE_NESTED_FIELD_SIZE_OFF', 6, 1)
    modified_code = replace_macro_with_null(modified_code, 'bpf_target_off', 4, 0)
    modified_code = replace_macro_with_null(modified_code, 'bpf_ctx_range_till', 3, 0)
    modified_code = replace_macro_with_null(modified_code, 'bpf_ctx_range', 2, 0)
    modified_code = replace_macro_with_null(modified_code, 'DECLARE_SOCKADDR', 3, 0)

    modified_code = replace_each_macros(modified_code)
    modified_code = replace_syscall(modified_code)
    modified_code = replace_static_macros(modified_code)
    modified_code = replace_module_param_null(modified_code)
    modified_code = comment_gnu_attributes(modified_code)
    modified_code = comment_lock_attributes(modified_code)

    # 写回原文件
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(modified_code)

    print(f"✅ 文件 {file_path} 已成功修改。")
