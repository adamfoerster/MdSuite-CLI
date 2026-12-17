# MdSuite CLI

CLI em Python (≥ 3.8) para as pastas Markdown dos apps da MdSuite (**MdBible, MdCalendar, MdHabits,
MdMoney, MdPrayer**), no mesmo formato dos apps. É uma camada fina sobre a
[MdSuite-API](../MdSuite-API), que é quem conhece os formatos em disco.

## Instalação

```powershell
pip install -e ..\MdSuite-API
pip install -e .
```

Comandos: `mdx` (ou `mdsuite-cli`, ou `python -m mdsuite_cli`).

## Configuração

Usa o mesmo `config.json` da `mdsuite` (`%APPDATA%\mdsuite\config.json`). Também aceita `--prayer PASTA`,
`MDPRAYER_VAULT`, etc. (flags e env têm precedência).

```powershell
mdx config --set prayer C:\Vault\Prayer --set money C:\Vault\MdMoney
mdx config
```

## Uso

```powershell
mdx prayer add --title "Família" --type request
mdx prayer today
mdx calendar add --title Dentista --start 2026-12-15T09:00 --end 2026-12-15T10:00
mdx calendar list --start 2026-12-01 --end 2026-12-31
mdx habits task-add --title Ler --points 5 --recurrence DAILY
mdx habits complete <id>
mdx habits balance
mdx money add Conta --date 2026-12-01 --note Mercado --amount 12.5 --group Comida
mdx money summary Conta 2026
mdx bible read "João 3.16-18" --plain
mdx bible plan-add --title Genesis --span "gen 1-50" --pace 4/day
```

`mdx <app> --help` lista os comandos de cada app. Saída em JSON; corpos complexos via
`--data '{...}'`, `--data @arquivo.json` ou `--data -` (stdin). Códigos de saída: 0 ok, 1 não encontrado, 2 erro de uso.

## Testes

```powershell
$env:PYTHONPATH="..\MdSuite-API"; python -m unittest discover -s tests
```
