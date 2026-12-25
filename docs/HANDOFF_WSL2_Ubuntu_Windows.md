# Handoff: ติดตั้ง WSL2 + Ubuntu บน Windows

คู่มือส่งต่อสำหรับคนที่จะติดตั้ง Ubuntu ในเครื่อง Windows เพื่อรันเครื่องมือที่ต้องใช้ Linux เช่น Apache Airflow ทำตามข้อ 1–6 ตามลำดับแล้วจะได้ Ubuntu ที่พร้อมใช้ Python

| เรื่อง | รายละเอียด |
| --- | --- |
| ผลลัพธ์ | Ubuntu 24.04 บน WSL2 พร้อม Python 3.12, `venv` และ `pip` |
| ดาวน์โหลด | ประมาณ 760 MB (WSL 370 MB + Ubuntu 390 MB) เวลาขึ้นกับความเร็วเน็ต |
| พื้นที่ไดรฟ์ C: | เผื่อไว้อย่างน้อย 5 GB |
| สิทธิ์ | ต้องเป็นผู้ดูแลเครื่อง (administrator) เฉพาะข้อ 2 |
| ทดสอบล่าสุด | 25 ธ.ค. 2026 บน Windows 11 build 26300, WSL 3.0.5, Ubuntu 24.04.5, Python 3.12.3 |

---

## 1. ตรวจเครื่องก่อนเริ่ม

1. กด `Win + R` พิมพ์ `winver` ต้องเป็น Windows 11 หรือ Windows 10 เวอร์ชัน 2004 ขึ้นไป
2. กด `Ctrl + Shift + Esc` → **Performance** → **CPU** บรรทัด **Virtualization** ต้องเป็น **Enabled**
3. เปิด PowerShell แล้วดูว่ามี WSL หรือ Ubuntu อยู่แล้วหรือไม่

   ```powershell
   wsl -l -v
   ```

   | ผลที่เห็น | ทำต่อที่ |
   | --- | --- |
   | `Windows Subsystem for Linux is not installed` | ข้อ 2 |
   | `has no installed distributions` | ข้อ 3 |
   | มีบรรทัด `Ubuntu...` และ VERSION เป็น `2` | ข้อ 5 |

---

## 2. ติดตั้ง WSL

> หน้าต่าง: **PowerShell แบบ Run as administrator** (กด Start พิมพ์ `PowerShell` คลิกขวา → Run as administrator)

```powershell
wsl --install --no-distribution
```

- กด **Yes** เมื่อ Windows ถามสิทธิ์
- ถ้าหน้าจอบอกให้รีสตาร์ท ให้รีสตาร์ทก่อนทำข้อ 3 บางเครื่องไม่ต้องรีสตาร์ท
- ตรวจผลด้วยคำสั่งนี้ ต้องเห็นบรรทัด `WSL version`

  ```powershell
  wsl --version
  ```

---

## 3. ติดตั้ง Ubuntu 24.04

> หน้าต่าง: **PowerShell ธรรมดา** ไม่ต้องใช้สิทธิ์ admin

```powershell
wsl --install -d Ubuntu-24.04 --no-launch
```

ตรวจผล ต้องเห็น `Ubuntu-24.04` และ VERSION เป็น `2` ส่วน STATE เป็น `Stopped` ถือว่าปกติ

```powershell
wsl -l -v
```

> [!NOTE]
> ระบุ `Ubuntu-24.04` ให้ชัด เพราะมาพร้อม Python 3.12 ซึ่ง Airflow 3.4.0 รองรับ (3.11–3.14) ถ้าสั่งแค่ `wsl --install` จะได้ Ubuntu รุ่นที่เป็นค่าเริ่มต้นในขณะนั้น ซึ่งอาจเป็นรุ่นอื่น

---

## 4. ตั้งชื่อผู้ใช้และรหัสผ่าน

เปิด Ubuntu ครั้งแรกด้วยคำสั่งนี้ หรือกด Start แล้วเปิดโปรแกรม **Ubuntu**

```powershell
wsl -d Ubuntu-24.04
```

รอจนขึ้น `Create a default Unix user account:` แล้วทำตามนี้

1. พิมพ์ชื่อผู้ใช้ ใช้ตัวพิมพ์เล็ก ไม่มีเว้นวรรค เช่น `student`
2. พิมพ์รหัสผ่าน 2 รอบ **หน้าจอจะไม่แสดงอะไรขณะพิมพ์** เป็นเรื่องปกติ
3. เสร็จแล้วจะเห็นบรรทัดคล้าย `student@ชื่อเครื่อง:~$`

รหัสผ่านนี้ใช้กับคำสั่ง `sudo` และไม่เกี่ยวกับรหัสผ่าน Windows

---

## 5. ติดตั้งเครื่องมือ Python

> หน้าต่าง: **Ubuntu** ตั้งแต่ข้อนี้ไป

```bash
sudo apt update
```

```bash
sudo apt install -y python3-venv python3-pip git
```

---

## 6. ตรวจว่าพร้อมใช้

```bash
python3 --version
```

```bash
python3 -m venv /tmp/vtest && echo "venv OK" && rm -rf /tmp/vtest
```

- [ ] `wsl -l -v` (ใน PowerShell) แสดง `Ubuntu-24.04` เป็น VERSION 2
- [ ] เปิด Ubuntu แล้วเข้าด้วยชื่อผู้ใช้ที่ตั้งไว้ ไม่ใช่ `root`
- [ ] `python3 --version` แสดง 3.12
- [ ] ขึ้น `venv OK`

---

## ใช้งานประจำวัน

| ต้องการ | คำสั่ง | หน้าต่าง |
| --- | --- | --- |
| เปิด Ubuntu | `wsl -d Ubuntu-24.04` | PowerShell |
| ไปที่โฟลเดอร์ home | `cd ~` | Ubuntu |
| ออกจาก Ubuntu | `exit` | Ubuntu |
| ดูสถานะ | `wsl -l -v` | PowerShell |
| ปิด WSL ทั้งหมดเพื่อคืนหน่วยความจำ | `wsl --shutdown` | PowerShell |
| อัปเดต WSL | `wsl --update` | PowerShell |

**ไฟล์ข้ามระบบ**

- เปิดไฟล์ของ Ubuntu จาก File Explorer: พิมพ์ `\\wsl.localhost\Ubuntu-24.04\home` ในช่อง address
- เปิดไฟล์ของ Windows จาก Ubuntu: ไดรฟ์ C: อยู่ที่ `/mnt/c` และ D: อยู่ที่ `/mnt/d`
- เก็บโปรเจกต์และ `.venv` ไว้ใน home ของ Ubuntu (`~`) เพราะทำงานบน `/mnt/c` หรือ `/mnt/d` จะช้ากว่ามาก

> [!WARNING]
> `wsl --shutdown` จะปิดทุกโปรแกรมที่รันอยู่ใน Ubuntu รวมถึง Airflow

---

## ปัญหาที่พบบ่อย

| อาการ | สาเหตุและวิธีแก้ |
| --- | --- |
| กดติดตั้งแล้วไม่มีอะไรเกิดขึ้น | หน้าต่างขอสิทธิ์อาจซ่อนอยู่ ดูไอคอนโล่กะพริบที่ taskbar แล้วกด Yes |
| ติดตั้งนานเหมือนค้าง | มักกำลังดาวน์โหลด เปิด File Explorer ไปที่ `%TEMP%` แล้วดูว่าไฟล์ `wsl...msi` หรือ `Ubuntu-24.04.wsl` ยังโตขึ้นหรือไม่ ถ้ายังโตให้รอต่อ |
| `sudo apt update` ช้าหรือหลุดกลางทาง | รันคำสั่งเดิมซ้ำได้เลย ไม่เสียหาย |
| error `0x80370102` ตอนเปิด Ubuntu | Virtualization ปิดอยู่ ให้เปิด Intel VT-x หรือ AMD SVM ใน BIOS/UEFI แล้วรีสตาร์ท |
| VERSION เป็น `1` | รัน `wsl --set-version Ubuntu-24.04 2` ใน PowerShell |
| `source` หรือ `sudo` is not recognized | พิมพ์คำสั่ง Linux ใน PowerShell ให้เปิด Ubuntu ก่อน |
| ลืมรหัสผ่าน Ubuntu | รัน `wsl -d Ubuntu-24.04 -u root passwd ชื่อผู้ใช้` ใน PowerShell แล้วตั้งใหม่ |
| เครื่องช้า มี `VmmemWSL` กินหน่วยความจำ | ปิดงานใน Ubuntu แล้วรัน `wsl --shutdown` |

> [!CAUTION]
> `wsl --unregister Ubuntu-24.04` ลบ Ubuntu **พร้อมไฟล์ทั้งหมดข้างใน** และกู้คืนไม่ได้ ใช้เฉพาะตอนต้องการเริ่มใหม่ และสำรองไฟล์ก่อนเสมอ

---

## ขั้นต่อไป: ใช้กับ Airflow Lab

> หน้าต่าง: **Ubuntu**

1. ดึงโค้ดของรายวิชามาไว้ใน Ubuntu

   ```bash
   cd ~ && git clone -b airflow_lab https://github.com/tanpharamut/SC-677-704-Advanced-Data-Analytics.git
   ```

2. ทำทางลัด `~/airflow_lab` ให้ตรงกับ path ที่ใบงานใช้

   ```bash
   ln -s ~/SC-677-704-Advanced-Data-Analytics/labs/airflow_lab ~/airflow_lab
   ```

3. ติดตั้งและเปิด Airflow ตาม[ใบงาน Airflow Lab](lab_handout_student.pdf) ข้อ 1.2 โดยหลังติดตั้ง Airflow ในขั้นที่ 2 ให้ลง pandas เพิ่มในหน้าต่างเดียวกัน เพราะ Lab 02, 04 และ 05 ต้องใช้

   ```bash
   pip install pandas --constraint "$CONSTRAINT_URL"
   ```

4. เปิด <http://localhost:8080> ในเบราว์เซอร์ของ Windows แล้วทำ Lab 01–05 ต่อ

ปัญหาของ Airflow บน Windows ดูเพิ่มที่[ใบงานฉบับ Windows](../labs/sc677704-airflow/SC677704_Worksheet_Airflow_Setup_Windows.md) ข้อ 11
