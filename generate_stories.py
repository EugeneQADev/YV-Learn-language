#!/usr/bin/env python3
"""Дописывает в stories.json рассказы, пока на каждом уровне не станет 100.
Запуск:  export ANTHROPIC_API_KEY=sk-ant-...   (ключ из console.anthropic.com)
         python3 generate_stories.py
Можно прерывать и запускать снова: файл сохраняется после каждой пачки."""
import json, os, re, sys, time, urllib.request

MODEL = os.environ.get('MODEL', 'claude-sonnet-5-5')
FILE, PER_LEVEL = 'stories.json', 100
# уровень: (слов от, слов до, рассказов за запрос, что использовать)
LEVELS = {
    'A1': (100, 150, 5, 'present simple, very common words, short simple sentences'),
    'A2': (150, 250, 5, 'past simple with many irregular verbs, simple connectors, everyday life'),
    'B1': (250, 350, 4, 'mixed tenses, reasons and opinions, phrasal verbs, irregular verbs'),
    'B2': (350, 450, 3, 'complex sentences, abstract ideas, idioms, passive and conditionals'),
    'C1': (450, 600, 3, 'nuanced vocabulary, varied syntax, subtle themes, irony'),
}
THEMES = ['travel', 'family', 'work', 'friendship', 'a small mystery', 'food and cooking', 'nature',
          'school and study', 'technology', 'health and sport', 'city life', 'a funny misunderstanding',
          'a lost thing', 'music and art', 'a difficult decision', 'weather', 'a trip by train or plane',
          'neighbours', 'a hobby', 'money', 'an old photograph', 'a surprise', 'animals', 'a journey home', 'a new beginning']

def ask(level, n, themes, used):
    lo, hi, _, grammar = LEVELS[level]
    prompt = f"""Write {n} different complete short stories for English learners at CEFR level {level}.
Each story: {lo}-{hi} words, a clear beginning, middle and end, 3-5 paragraphs separated by a blank line.
Language: {grammar}. Themes (one per story, in this order): {', '.join(themes)}.
Use varied characters, names and places. Plain straight double quotes for dialogue.
Do NOT reuse these titles: {'; '.join(used[-60:]) or 'none'}.
Also give a natural Russian translation with the SAME number of paragraphs, separated by a blank line.
Return ONLY a JSON array of {n} objects: {{"title": "...", "en": "...", "ru": "..."}}. Paragraph breaks are \\n\\n inside the strings."""
    body = json.dumps({'model': MODEL, 'max_tokens': 14000, 'messages': [{'role': 'user', 'content': prompt}]}).encode()
    req = urllib.request.Request('https://api.anthropic.com/v1/messages', body, {
        'content-type': 'application/json', 'anthropic-version': '2023-06-01',
        'x-api-key': os.environ['ANTHROPIC_API_KEY']})
    with urllib.request.urlopen(req, timeout=600) as r:
        text = json.load(r)['content'][0]['text']
    return json.loads(re.search(r'\[.*\]', text, re.S).group(0))

def valid(s, level, titles):
    lo, hi = LEVELS[level][:2]
    try:
        words = len(s['en'].split())
        return (lo * 0.8 <= words <= hi * 1.3 and s['title'] not in titles and re.search('[а-яё]', s['ru'])
                and s['en'].count('\n\n') == s['ru'].count('\n\n'))
    except Exception:
        return False

def main():
    if 'ANTHROPIC_API_KEY' not in os.environ:
        sys.exit('Задайте ANTHROPIC_API_KEY')
    stories = json.load(open(FILE, encoding='utf-8')) if os.path.exists(FILE) else []
    call = 0
    for level, (_, _, per_call, _) in LEVELS.items():
        while sum(s['level'] == level for s in stories) < PER_LEVEL:
            have = [s for s in stories if s['level'] == level]
            n = min(per_call, PER_LEVEL - len(have))
            themes = [THEMES[(call + i) % len(THEMES)] for i in range(n)]
            call += 1
            try:
                batch = ask(level, n, themes, [s['title'] for s in have])
            except Exception as e:
                print('ошибка, повтор через 10 с:', e); time.sleep(10); continue
            titles = {s['title'] for s in have}
            for s in batch:
                if valid(s, level, titles) and len(have) < PER_LEVEL:
                    titles.add(s['title'])
                    stories.append({'id': f"{level.lower()}-{len(have) + 1}", 'level': level,
                                    'title': s['title'].strip(), 'en': s['en'].strip(), 'ru': s['ru'].strip()})
                    have.append(stories[-1])
            tmp = FILE + '.tmp'
            json.dump(stories, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            os.replace(tmp, FILE)
            print(level, sum(s['level'] == level for s in stories), '/', PER_LEVEL)

main()
