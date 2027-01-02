# HoyoThai

ข้อมูลตัวละคร Honkai: Star Rail และ Zenless Zone Zero ภาษาไทยอ่านง่าย

เปิดเว็บ: https://codecc2.github.io/HoyoThai/

เว็บแฟนเมด ไม่ได้เกี่ยวข้องกับ HoYoverse รูปและข้อความในเกมเป็นของ HoYoverse

## ข้อมูลอัปเดตเองยังไง

GitHub Action [`update.yml`](.github/workflows/update.yml) รันทุกพฤหัส เสาร์ อาทิตย์ 19:37 น. เวลาไทย ดึงจาก [nanoka.cc](https://nanoka.cc) เฉพาะรอบที่ยังไม่มี
กดรันเองได้ที่แท็บ Actions > อัปเดตข้อมูลตัวละคร > Run workflow

| อัปเดตเอง | ต้องมีคนเขียน |
| --- | --- |
| ตัวใหม่ทั้งตัวจริงและเบต้า พร้อมรูป เป็นข้อความอังกฤษ | สรุปไทยของตัวใหม่ |
| ข้อความอังกฤษล่าสุดของตัวที่ถูกแก้ | แก้สรุปไทยเดิมให้ตรง |
| ประวัติทุกรอบเบต้าและทุกแพตช์ พร้อมเทียบว่าเปลี่ยนอะไร | |
| ค่าสเตตัสและตัวคูณท่าของ ZZZ | |
| ป้ายบอกว่าตัวไหนยังไม่มีสรุปไทย หรือสรุปไทยเก่ากว่าเกม | |
| | Light Cone ประจำตัวของ HSR (ตัวใหม่จะขึ้นว่ายังไม่มีข้อมูล) |

ถ้าดึงไม่ได้หรือข้อมูลขาด ของเดิมจะไม่ถูกแตะ และรอบนั้นขึ้นว่า failed ในแท็บ Actions

## ไฟล์

- `index.html` หน้าแรก, `hsr/` กับ `zzz/` หน้าเว็บของแต่ละเกม, `auto.js` ส่วนที่อ่านข้อมูลที่ดึงเอง
- เขียนมือ: `hsr/chars.json`, `zzz/agents.json` (สรุปไทย), `hsr/lc.json` (Light Cone ประจำตัว), `en.json`, `old.json`, `beta.json`, `beta-en.json`
- Action สร้างเอง อย่าแก้มือ: `auto.json`, `auto-en.json`, `ver/`, `data/`
- `tools/update.py` ดึงและสร้างข้อมูล, `tools/kits.py` แปลงไฟล์ต้นทาง, `tools/check.js` วาดทุกหน้าเช็กก่อนเก็บ, `tools/ids.json` จับคู่เลขตัวละครกับชื่อไฟล์

## เพิ่มหรือแก้สรุปไทย

1. ตัวใหม่: เพิ่มใน `chars.json` หรือ `agents.json` โดยใช้ `id` เดียวกับใน `auto.json`
2. ตัวที่ขึ้นว่าสรุปไทยเก่า: แก้ข้อความ แล้วรัน `python3 tools/update.py thai hsr <id>` (หรือ `zzz`)
3. รัน `python3 tools/update.py` แล้ว `node tools/check.js` ก่อน push

ลองในเครื่อง: `python3 -m http.server` แล้วเปิด http://localhost:8000
