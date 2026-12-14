#!/usr/bin/env python3
"""Генератор references/norms-index.md из references/catalog.yaml (TASK-001, R9).

    python build_index.py          пересобрать индекс
    python build_index.py --check  код 1, если индекс устарел или его нет

Нужен Python 3 и PyYAML. Файлы читаются и пишутся в UTF-8.
"""

import argparse
import sys
from pathlib import Path

import yaml

REFS = Path(__file__).resolve().parent / "skills" / "cross-model-review" / "references"
CATALOG = REFS / "catalog.yaml"
INDEX = REFS / "norms-index.md"


def load(text):
    """Данные каталога и узлы записей `entries` с позициями в тексте."""
    loader = yaml.SafeLoader(text)
    try:
        root = loader.get_single_node()
        data = loader.construct_document(root)
    finally:
        loader.dispose()
    entries = next(value for key, value in root.value if key.value == "entries")
    return data, entries.value


def line_range(node, lines, rule_id):
    """Строки записи в каталоге, с 1 и включительно, без хвостовых пустых строк и комментариев."""
    start = node.start_mark.line
    end = min(node.end_mark.line, len(lines))  # строка следующего токена, не входит в запись
    while end > start + 1 and (not lines[end - 1].strip() or lines[end - 1].lstrip().startswith("#")):
        end -= 1
    if lines[start].strip() != f"- id: {rule_id}":
        raise ValueError(f"{rule_id}: запись начинается не там, где ожидалось (строка {start + 1})")
    return start + 1, end


def render(data, nodes, lines):
    out = [
        "# Индекс норм",
        "",
        f"Сгенерирован `build_index.py` из `catalog.yaml` версии {data['version']}. Не редактировать.",
        "",
        "Полная запись правила — в `catalog.yaml`, строки указаны под заголовком правила. "
        "Читать её при необходимости, например чтобы сверить пример-двойник (`examples.twin`).",
        "",
        "## Схемы аргументации",
    ]
    for scheme in data["schemes"].values():
        out += ["", f"### {scheme['name']}", "", f"Шаблон: {scheme['pattern']}", "", "Критические вопросы:"]
        out += [f"- {question}" for question in scheme["critical_questions"]]

    out += ["", "## Правила"]
    for rule, node in zip(data["entries"], nodes, strict=True):
        first, last = line_range(node, lines, rule["id"])
        applicability = rule.get("applicability") or {}
        out += [
            "",
            f"### {rule['id']} — {rule['name']['ru']}",
            "",
            f"`catalog.yaml:{first}-{last}`",
            "",
            f"Норма: {rule['norm']}",
        ]
        for title, key in (("Применимо (`when`)", "when"), ("Неприменимо (`not_when`)", "not_when")):
            items = applicability.get(key) or []
            if items:
                out += ["", f"{title}:"] + [f"- {item}" for item in items]
    return "\n".join(out) + "\n"


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Индекс норм из catalog.yaml.")
    parser.add_argument("--check", action="store_true", help="не писать файл, а проверить, что индекс актуален")
    args = parser.parse_args()

    text = CATALOG.read_text(encoding="utf-8")
    data, nodes = load(text)
    index = render(data, nodes, text.splitlines())

    if args.check:
        current = INDEX.read_text(encoding="utf-8") if INDEX.exists() else None
        if current != index:
            print(f"{INDEX.name} устарел или отсутствует: запустите build_index.py", file=sys.stderr)
            return 1
        print(f"{INDEX.name} актуален (каталог {data['version']})")
        return 0

    INDEX.write_text(index, encoding="utf-8", newline="\n")
    print(f"{INDEX.name}: каталог {data['version']}, схем {len(data['schemes'])}, правил {len(data['entries'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
