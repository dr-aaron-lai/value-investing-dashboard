"""把 dashboard-template.html 的 {{占位符}} 换成公司内容，生成看板页面。

用法：
    python -B build_page.py <content.json> <输出目录> [--template <模板路径>]
                            [--standalone <CSV 目录>] [--d3 <本地 d3.min.js>]

输出：
- index.html 与 page.json：给 Claude 看板（Data Artifact）用，数据由看板环境提供。
- standalone.html（加 --standalone 时）：单个 HTML 文件，内含 5 个 CSV、运行时垫片与默认样式，
  用任何浏览器直接打开即可，不依赖 Claude。d3 默认从 jsDelivr 加载；离线使用时用 --d3 内联本地文件。

content.json 是 {占位符名: HTML 片段} 的对象，键名见 references/content-placeholders.md。
任一占位符缺失、多余，或片段含 <script> / on…= / innerHTML，都会报错退出，不生成文件。
"""
import html as htmllib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, '..', 'assets')
DEFAULT_TEMPLATE = os.path.join(ASSETS, 'dashboard-template.html')
DATASETS = ['fin', 'market', 'analysts', 'dcf_inputs', 'prices']
D3_CDN = 'https://cdn.jsdelivr.net/npm/d3@7.9.0/dist/d3.min.js'


def take_opt(args, name):
    if name not in args:
        return None
    i = args.index(name)
    if i + 1 >= len(args):
        raise SystemExit(f'{name} 后面要跟路径')
    val = args[i + 1]
    del args[i:i + 2]
    return val


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def standalone_page(page, content, csv_dir, d3_path):
    data = {}
    for ds in DATASETS:
        p = os.path.join(csv_dir, ds + '.csv')
        if not os.path.exists(p):
            raise SystemExit(f'--standalone 目录缺少 {ds}.csv')
        data[ds] = read(p)
    # 防止 CSV 文本里的 </script> 提前结束脚本块
    data_js = json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
    if d3_path:
        d3_tag = '<script>\n' + read(d3_path).replace('</script', '<\\/script') + '\n</script>'
    else:
        d3_tag = f'<script src="{D3_CDN}"></script>'
    title = htmllib.escape(re.sub(r'<[^>]+>', '', content.get('TITLE', '价值投资看板')))
    return '\n'.join([
        '<!DOCTYPE html>',
        '<html lang="zh-CN">',
        '<head>',
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f'<title>{title}</title>',
        '<style>\n' + read(os.path.join(ASSETS, 'standalone', 'theme.css')) + '\n</style>',
        d3_tag,
        '<script>window.__BS_DATA__ = ' + data_js + ';</script>',
        '<script>\n' + read(os.path.join(ASSETS, 'standalone', 'runtime.js')) + '\n</script>',
        '</head>',
        '<body>',
        page,
        '</body>',
        '</html>',
        '',
    ])


def main():
    args = sys.argv[1:]
    template = take_opt(args, '--template') or DEFAULT_TEMPLATE
    csv_dir = take_opt(args, '--standalone')
    d3_path = take_opt(args, '--d3')
    if len(args) != 2:
        raise SystemExit(__doc__)
    content_path, out_dir = args
    page = read(template)
    content = json.loads(read(content_path))

    needed = set(re.findall(r'\{\{([A-Z_]+)\}\}', page))
    given = set(content)
    errors = []
    if needed - given:
        errors.append(f'缺少占位符：{sorted(needed - given)}')
    if given - needed:
        errors.append(f'模板里没有这些键：{sorted(given - needed)}')
    for k, v in content.items():
        if not isinstance(v, str):
            errors.append(f'{k} 必须是字符串')
        elif re.search(r'<script|\son\w+\s*=|innerHTML|<iframe|<form', v, re.I):
            errors.append(f'{k} 含被看板禁止的脚本或属性')
        elif ',' in v and k in ('LP', 'PREV_FY'):
            errors.append(f'{k} 不能含逗号')
    if errors:
        raise SystemExit('\n'.join(errors))

    for k, v in content.items():
        page = page.replace('{{' + k + '}}', v)
    if '{{' in page:
        raise SystemExit('替换后仍有残留的 {{…}}')

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, 'index.html'), 'w', encoding='utf-8', newline='') as f:
        f.write(page)
    with open(os.path.join(out_dir, 'page.json'), 'w', encoding='utf-8') as f:
        json.dump({'text': page}, f, ensure_ascii=False)
    size = len(page.encode('utf-8'))
    print(f'已生成 index.html 与 page.json（{size:,} 字节，Claude 看板单文档上限 256 KB）')
    if size > 250_000:
        raise SystemExit('页面过大，接近 256 KB 上限')

    if csv_dir:
        out = os.path.join(out_dir, 'standalone.html')
        with open(out, 'w', encoding='utf-8', newline='') as f:
            f.write(standalone_page(page, content, csv_dir, d3_path))
        how = '已内联本地 d3' if d3_path else f'd3 从 {D3_CDN} 加载，需联网'
        print(f'已生成 standalone.html（{how}），用浏览器直接打开即可')


if __name__ == '__main__':
    main()
