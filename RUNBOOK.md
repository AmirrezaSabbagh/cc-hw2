# دستور اجرای تمرین و تهیه مدارک

این دستورها برای Bash در Linux یا WSL هستند. از ریشه repository شروع کنید. Docker باید در حال اجرا باشد. برای هر تصویر نام کاربری یا hostname در ترمینال دیده شود. فقط نام‌های پروژه آزمایشی خودتان را حذف کنید. هیچ خروجی یا اسکرین‌شاتی از Docker یا GitHub در محیط تهیه کد جعل نشده است.

## 0. Repository و مشخصات سیستم
```bash
uname -a
docker version
docker compose version
git --version
```
از فایل Git bundle همراه بسته برای حفظ commitهای جداگانه استفاده کنید: `git clone -b main CC_HW2_40231063.bundle cc-hw2` سپس `cd cc-hw2`. یک repo عمومی خالی به نام `cc-hw2` در حساب خودتان بسازید؛ قبل از push در Settings > Pages > Source گزینه GitHub Actions را انتخاب کنید. اگر bundle را clone کردید، origin را با آدرس repo خودتان عوض کنید. تاریخچه را بررسی کنید: `git log --oneline`.

## 1. Docker (fig1–6)
```bash
docker pull gosonic/sonic:latest
docker images
docker image history gosonic/sonic:latest
docker image inspect gosonic/sonic:latest --format 'Ports={{json .Config.ExposedPorts}} Layers={{len .RootFS.Layers}}'
```
fig1: pull و history و inspect. مقدار port واقعی را از inspect بردارید؛ به‌جای `PORT` قرار دهید:
```bash
read -rp 'Container port from inspect: ' PORT
docker run -d --name cc-hello -p 8080:$PORT gosonic/sonic:latest
curl http://localhost:8080/
docker logs cc-hello
```
fig2: مرورگر localhost:8080 و log.
```bash
docker run -d --name cc-hello2 -p 8081:$PORT gosonic/sonic:latest
docker ps
curl -I http://localhost:8080/
curl -I http://localhost:8081/
docker stop cc-hello cc-hello2
docker rm cc-hello cc-hello2
docker ps -a
docker images gosonic/sonic
```
fig3: هر دو قبل از حذف، و پس از حذف. سپس:
```bash
cd part1
docker build -f Dockerfile.original -t full .
docker run --rm full
docker build -f Dockerfile.slim -t slim .
docker images full
docker images slim
```
fig4: build و چهار خط. fig5: مقایسه حجم و انتقال واقعی:
```bash
read -rp 'GitHub username (lowercase): ' GHUSER
# PAT classic دارای write:packages را بدون چاپ در ترمینال وارد کنید.
read -rsp 'GitHub package token: ' TOKEN; echo
printf '%s' "$TOKEN" | docker login ghcr.io -u "$GHUSER" --password-stdin
unset TOKEN
docker tag slim ghcr.io/$GHUSER/cc-hello:slim
docker push ghcr.io/$GHUSER/cc-hello:slim
docker image rm ghcr.io/$GHUSER/cc-hello:slim slim
docker pull ghcr.io/$GHUSER/cc-hello:slim
docker run --rm ghcr.io/$GHUSER/cc-hello:slim
docker logout ghcr.io
```
در GitHub package settings، cc-hello را public کنید. سپس آزمایش cache:
```bash
docker build --progress=plain -t full .
printf '\n# cache experiment\n' >> app.py
docker build --progress=plain -t full .
git restore app.py
```
fig6: خط CACHED مربوط به pip install در build دوم.

## 2. Secret (fig13)
```bash
cd secrets
docker build -f Dockerfile.leaky -t secret-leaky .
docker run --rm secret-leaky
docker save -o leaky.tar secret-leaky
python check_layers.py leaky.tar --expect leaky
docker build --no-cache -f Dockerfile.secret --secret id=demo,src=secret.txt -t secret-safe .
docker run --rm secret-safe
docker save -o safe.tar secret-safe
python check_layers.py safe.tar --expect safe
docker image inspect secret-safe
docker image history --no-trunc secret-safe
rm leaky.tar safe.tar
cd ../..
```
fig13: false در runtime، مقدار آزمایشی در لایه COPY و عدم وجود در نسخه safe. فایل tar را تحویل ندهید.

## 3. Compose تک نمونه (fig7–9)
```bash
cd part2
cp .env.example .env
python -m pip install -r requirements-dev.txt
pytest
docker build -t lab-queue:local .
docker run --rm -d --name queue-smoke -p 8000:8000 lab-queue:local
curl http://localhost:8000/health
docker stop queue-smoke
docker compose -p cc-single -f compose.single.yaml up -d --build
```
Postman: collection را Import کنید. health، سه join با نام‌های متفاوت، یک next. fig7: پاسخ‌ها و Compose. سپس:
```bash
docker ps -a
docker stats --no-stream
docker volume inspect cc-single_queue-data
docker inspect $(docker compose -p cc-single -f compose.single.yaml ps -q app) --format '{{json .Mounts}}'
docker compose -p cc-single -f compose.single.yaml exec app cat /data/queue.txt
docker compose -p cc-single -f compose.single.yaml rm -s -f app
docker compose -p cc-single -f compose.single.yaml up -d app
docker compose -p cc-single -f compose.single.yaml exec app cat /data/queue.txt
```
fig8: stats و mount؛ fig9: queue.txt قبل و بعد. سپس یک کامنت تغییر دهید و rebuild را ثبت کنید:
```bash
printf '\n# rebuild demo\n' >> app/server.py
docker compose -p cc-single -f compose.single.yaml up -d --build
git restore app/server.py
docker compose -p cc-single -f compose.single.yaml down
cd ..
```

## 4. Race condition (fig14)
از root، commit بدون قفل را با `git log --oneline` پیدا کنید (در گزارش SHA آمده). یک worktree مستقل بسازید:
```bash
git worktree add --detach ../cc-unlocked bba5934545cc6cfca8d0ec53a776274cabc1caae
cd ../cc-unlocked/part2
cp .env.example .env
docker compose -p cc-before up -d --build --scale app=3 app
docker compose -p cc-before up -d --no-deps proxy
docker compose -p cc-before restart proxy
docker compose -p cc-before ps
python tools/concurrent_join.py --url http://localhost:8000 --drain
docker compose -p cc-before logs proxy
docker compose -p cc-before down -v
```
به repo اصلی برگردید، از part2 نسخه اصلاح‌شده را با نام پروژه `cc-after` بالا بیاورید (همان دستورهای بالا با نام جدید). `python tools/concurrent_next.py --url http://localhost:8000` را هم اجرا کنید. fig14: قبل/بعد، سه replica، سه upstream متفاوت و آزمون next. سپس down (فقط volume آزمایشی با -v حذف شود).

## 5. GitHub (fig10–12)
از root پروژه اصلی (پس از تنظیم Pages) اولین push را انجام دهید. قبل از public کردن repo، بررسی کنید اطلاعات شخصی/رمز اضافه‌ای در فایل‌ها نباشد. خود صورت تمرین انتشار نام و شماره را خواسته است.
```bash
git remote set-url origin https://github.com/YOUR_USERNAME/cc-hw2.git
git push -u origin main
```
اگر remote موجود نیست: `git remote add origin ...`. در Actions صبر کنید تا main کامل شود. Package lab-queue را public کنید. tag اول و جمله اول Pages را یادداشت کنید. سپس:
```bash
git switch -c update-site
python - <<'PY'
from pathlib import Path
p = Path('part2/site/index.html')
p.write_text(p.read_text().replace('Cloud computing starts with containers.', 'Continuous delivery makes releases repeatable.'))
PY
git add part2/site/index.html
git commit -m 'Update site sentence for second release'
git push -u origin update-site
```
در GitHub یک Pull Request به main باز کنید. fig10: lint/test/build موفق، push/tag/pages skipped. Merge کنید و بعد `git switch main; git pull --ff-only`. fig11: Actions main + Git tags + registry latest و version. fig12: Pages جمله دوم، سپس Actions > Deploy old version > Run workflow > Branch main > tag اول. پس از موفقیت صفحه را refresh کنید و جمله/نسخه اول را ثبت کنید؛ تصویر ورودی workflow را هم ثبت کنید. rollback فقط سایت است نه latest image.

## 6. Bonus 1 و 2
از part2، بعد از خاموش کردن پروژه اصلی:
```bash
docker compose -p cc-bonus -f compose.bonus.yaml up -d --build --scale app=3 app
docker compose -p cc-bonus -f compose.bonus.yaml up -d --scale app=3
docker compose -p cc-bonus -f compose.bonus.yaml restart proxy
docker compose -p cc-bonus -f compose.bonus.yaml ps
python tools/concurrent_join.py --url http://localhost:8000 --drain
python tools/concurrent_next.py --url http://localhost:8000
curl -X POST -H 'Content-Type: application/json' -d '{"name":"Persistent"}' http://localhost:8000/join
docker compose -p cc-bonus -f compose.bonus.yaml rm -s -f db
docker compose -p cc-bonus -f compose.bonus.yaml up -d db
# پس از healthy شدن db:
curl -X POST http://localhost:8000/next
```
bonus1: پاسخ Persistent و سرویس‌ها. برای bonus2، Targets و queryهای README بخش دوم را در Prometheus بررسی کنید. چند دقیقه بار ایجاد کنید (صف قبل از هر batch خالی):
```bash
for i in 1 2 3 4 5; do
  python tools/concurrent_join.py --url http://localhost:8000 --drain || break
  curl -X POST -H 'Content-Type: application/json' -d '{"name":""}' http://localhost:8000/join
  sleep 20
done
docker compose -p cc-bonus -f compose.bonus.yaml stop db
curl -X POST -H 'Content-Type: application/json' -d '{"name":"Test"}' http://localhost:8000/join
sleep 15
docker compose -p cc-bonus -f compose.bonus.yaml start db
```
پس از healthy شدن، health و join/next را دوباره بررسی کنید. bonus2: Targets، request rate، errors، mean/p95 latency، redis_up، memory و command rate پیش/حین/پس از قطعی. فایل report.pdf را با خروجی‌های واقعی، URL و اندازه و port و نمودارها نهایی کنید.
