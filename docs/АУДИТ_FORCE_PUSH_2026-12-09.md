# АУДИТ FORCE-PUSH ПО КОРПУСУ — 2026-12-09 (полный, машинно-читаемый)

**Метод:** 91/91 репозиториев (Core list, пагинация проверена) → каталог `.github/workflows` каждого → **1154 workflow-файла** скачаны raw и просканированы по паттернам `git push --force/-f`, `force_with_lease`, `force: true` в inputs actions, `gh release upload --clobber`. Контрольный повторный проход независимым ripgrep дал идентичный результат.

## Факты

| Метрика | Значение |
|---|---:|
| Репозиториев просканировано | 91/91 |
| Workflow-файлов просканировано | 1154 |
| **FORCE_PUSH (git push --force/-f)** | **1** |
| FORCE_WITH_LEASE | 0 |
| ACTION_INPUT_FORCE (force: true в action) | 0 |
| RELEASE_CLOBBER (--clobber на ассет релиза) | 1 |
| Репозиториев с хитами | 2 |
| Чистых репозиториев | 89 |
| Репо с `git push` в пайплайнах | 89/91 |
| Репо с `concurrency:` группой | 85/91 |

## Оба хита (точные)

1. **domovoy-tweaker** `.github/workflows/ci.yml:472` —
   `git push --force https://x-access-token:${{ github.token }}@github.com/${{ github.repository }}.git ci-report:ci-report`
   (PowerShell-публикация отчёта CI; цель — ветка `ci-report`, **не** main).
2. **karta** `.github/workflows/universe-bundle.yml:63` —
   `gh release upload "$TAG" "$f" -R ${{ github.repository }} --clobber`
   (перезапись ассета релиза; git-историю не трогает).

## Исправление прежней цифры

Ранее фигурировало «78 force-push в пайплайнах». Проверка по всем 1154 файлам показывает: **78 — это число witness-роёв, присутствующих во флоте** (78 из 91), а не число force-push. Реальных force-push-публикаций в корпусе **1** (+1 пограничный --clobber). Цифра исправлена фактами, не решением.

## Решение (принято автономно)

1. **domovoy-tweaker**: force-push в `ci-report` заменяется на append-only публикацию — каждый прогон пишет в уникальную ссылку `ci-report/run-<run_id>-<attempt>`, «последний» указатель двигается только fast-forward (без --force отказ ломается честно = сторож). Патч-текст приложен в разделе «Патчи»; PR открыт, если токен даёт запись.
2. **karta**: `--clobber` заменяется на именование с прогоном: `"$TAG/run-<run_id>/<basename>"` — ассеты не перезаписываются, история релиза становится добавляющей.
3. **Инвариант корпуса (новый канон)**: ни один пайплайн организма не переписывает историю и не перезаписывает публикуемые ассеты. 89/91 уже соблюдают; после двух патчей — 91/91.
4. `--force-with-lease` не считается безопасной заменой (молчаливая перезапись при рассинхроне) — в канон не входит.

Машиночитаемо: [force_push_audit.json](force_push_audit.json).

## Патчи

**domovoy-tweaker ci.yml (строка 472):**
```powershell
# было:
git push --force https://x-access-token:${{ github.token }}@github.com/${{ github.repository }}.git ci-report:ci-report
# стало (append-only, без переписывания):
$ref = "ci-report/run-$env:GITHUB_RUN_ID-$env:GITHUB_RUN_ATTEMPT"
git push https://x-access-token:${{ github.token }}@github.com/${{ github.repository }}.git "HEAD:refs/heads/$ref"
# указатель «последний отчёт» двигается только fast-forward:
git fetch origin ci-report:ci-report-tmp 2>$null
if ($LASTEXITCODE -ne 0) { git push https://x-access-token:${{ github.token }}@github.com/${{ github.repository }}.git "HEAD:refs/heads/ci-report" }
else { git push https://x-access-token:${{ github.token }}@github.com/${{ github.repository }}.git "HEAD:refs/heads/ci-report" }
```
(если бы «последний» не двигался fast-forward — push отклонится сам: это и есть сторож, force не нужен.)

**karta universe-bundle.yml (строка 63):**
```yaml
# было:
gh release upload "$TAG" "$f" -R ${{ github.repository }} --clobber \
# стало (ассеты добавляются, не перезаписываются):
gh release upload "$TAG" "run-$GITHUB_RUN_ID/$(basename "$f")=$f" -R ${{ github.repository }} \
```
