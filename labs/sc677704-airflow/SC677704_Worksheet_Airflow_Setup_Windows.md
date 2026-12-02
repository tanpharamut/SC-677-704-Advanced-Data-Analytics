# ใบงานฉบับ Windows: ติดตั้ง Apache Airflow และรัน DAG แรกด้วย WSL2

**รายวิชา:** SC 677 704 การวิเคราะห์ข้อมูลขั้นสูง (Advanced Data Analytics)  
**ใบงานต้นฉบับ:** [SC677704_Worksheet_Airflow_Setup.md](SC677704_Worksheet_Airflow_Setup.md)  
**เวอร์ชันที่ใช้:** Apache Airflow 3.4.0  
**เวลาที่ใช้:** ประมาณ 60–75 นาที (รวมติดตั้ง WSL2 และรีสตาร์ทเครื่อง)

ฉบับนี้เรียงขั้นตอนของใบงานต้นฉบับใหม่สำหรับเครื่อง Windows โดยบอกว่าแต่ละคำสั่งต้องพิมพ์ในหน้าต่างไหน และรวมปัญหาที่พบบ่อยบน Windows ไว้ท้ายใบงาน

> [!IMPORTANT]
> Airflow **ติดตั้งบน Windows ได้ แต่รันไม่ได้** คำสั่ง `airflow version`, `airflow standalone` และ `airflow dags test` จะขึ้น `ModuleNotFoundError: No module named 'fcntl'` เพราะ Airflow ใช้ส่วนที่มีเฉพาะบน Linux และ macOS
> วิธีรัน Airflow บน Windows คือใช้ **WSL2** (Windows Subsystem for Linux) ซึ่งเป็น Ubuntu ที่รันอยู่ใน Windows และเปิดหน้าเว็บ Airflow จากเบราว์เซอร์ของ Windows ได้ตามปกติ

---

## เลือกวิธีติดตั้ง

| วิธี | รัน Airflow และทำใบงานได้ครบ | เหมาะกับ | ขั้นตอน |
| --- | :---: | --- | --- |
| **A. WSL2 + Ubuntu** | ✅ | ทำใบงานและถ่ายภาพหน้าจอส่งงาน | ข้อ 0–11 |
| **B. `.venv` บน Windows ด้วย Python (pip)** | ❌ เขียนและตรวจโค้ดได้อย่างเดียว | เขียน DAG ใน VS Code บน Windows ให้ import และ autocomplete ได้ | [ข้อ 12](#12-ทางเลือก-ติดตั้ง-airflow-ใน-venv-บน-windows-ด้วย-python) |

> ต้องทำ **วิธี A** เพื่อส่งงาน ส่วนวิธี B เป็นตัวเสริม ทำทั้งสองวิธีพร้อมกันได้ เช่น เขียนโค้ดบน Windows แล้วคัดลอกไปรันใน Ubuntu

---

## ภาพรวม: พิมพ์คำสั่งที่หน้าต่างไหน

| หน้าต่าง | บรรทัดคำสั่งหน้าตาแบบนี้ | ใช้ในขั้นตอน |
| --- | --- | --- |
| **PowerShell** (Run as administrator) | `PS C:\WINDOWS\system32>` | ข้อ 2 ติดตั้ง WSL2 (ครั้งเดียว) |
| **Ubuntu** | `username@ชื่อเครื่อง:~$` | ข้อ 3 เป็นต้นไป **ทุกคำสั่ง** |
| **เบราว์เซอร์บน Windows** | – | เปิดหน้าเว็บ Airflow ที่ `http://localhost:8080` |
| **File Explorer หรือ VS Code** | – | เปิดและแก้ไขไฟล์ DAG |

> [!WARNING]
> คำสั่ง `source`, `export`, `mkdir -p` และ `.venv/bin/activate` เป็นคำสั่งของ Linux ถ้าพิมพ์ใน PowerShell หรือ Command Prompt จะ error ทุกบรรทัด

---

## 0. ล้างสิ่งที่เคยลองทำใน PowerShell (ถ้ามี)

ถ้าเคยพิมพ์คำสั่งของใบงานใน PowerShell ในโฟลเดอร์ `labs\sc677704-airflow` จนเกิดโฟลเดอร์ `.venv` (หรือ `.venv\bin\activate` ที่เป็นโฟลเดอร์) ให้ลบทิ้งก่อน เพราะวิธี A จะสร้าง venv ใหม่ใน Ubuntu ส่วนวิธี B จะสร้างใหม่ให้ถูกต้องในข้อ 12.1

1. ถ้าบรรทัดคำสั่งมี `(.venv)` นำหน้า ให้ปิดก่อน

   ```powershell
   deactivate
   ```

2. ตรวจว่าอยู่ในโฟลเดอร์ `labs\sc677704-airflow` จริง (ผลต้องลงท้ายด้วย `labs\sc677704-airflow`)

   ```powershell
   Get-Location
   ```

3. ลบโฟลเดอร์ `.venv` ของโฟลเดอร์นี้

   ```powershell
   Remove-Item -Recurse -Force .venv
   ```

> [!CAUTION]
> ห้ามรันข้อ 3 ที่โฟลเดอร์หลักของ repo เพราะ `.venv` ที่นั่นเก็บไลบรารีของรายวิชา (pandas, scikit-learn, Jupyter และ Airflow สำหรับเขียนโค้ด)

---

## 1. ตรวจเครื่องก่อนเริ่ม

| รายการ | ข้อกำหนด | วิธีตรวจ |
| --- | --- | --- |
| Windows | Windows 10 เวอร์ชัน 2004 ขึ้นไป หรือ Windows 11 | กด `Win + R` พิมพ์ `winver` แล้วกด Enter |
| Virtualization | ต้องเปิด (Enabled) | เปิด Task Manager (`Ctrl + Shift + Esc`) → **Performance** → **CPU** → ดูบรรทัด **Virtualization** |
| หน่วยความจำ | อย่างน้อย 4 GB (แนะนำ 8 GB) | Task Manager → **Performance** → **Memory** |
| พื้นที่ว่างไดรฟ์ C: | ประมาณ 5 GB | File Explorer → **This PC** |
| สิทธิ์ผู้ดูแลเครื่อง | ต้องเปิด PowerShell แบบ Run as administrator ได้ | – |

ถ้า **Virtualization: Disabled** ต้องเข้า BIOS/UEFI ของเครื่องเพื่อเปิด Intel VT-x หรือ AMD SVM ก่อน (วิธีเข้า BIOS ต่างกันตามยี่ห้อเครื่อง)

---

## 2. ติดตั้ง WSL2 และ Ubuntu

> หน้าต่าง: **PowerShell แบบ Run as administrator**

1. กดปุ่ม Start พิมพ์ `PowerShell` คลิกขวาที่ **Windows PowerShell** แล้วเลือก **Run as administrator**
2. ติดตั้ง WSL2 พร้อม Ubuntu

   ```powershell
   wsl --install
   ```

3. **รีสตาร์ทเครื่อง**
4. หลังรีสตาร์ท หน้าต่าง Ubuntu มักเปิดขึ้นเองเพื่อติดตั้งต่อ ถ้าไม่เปิด ให้กด Start แล้วเปิดโปรแกรม **Ubuntu**
5. ตั้งชื่อผู้ใช้และรหัสผ่านของ Ubuntu ตามที่ระบบถาม
   - ชื่อผู้ใช้ใช้ตัวพิมพ์เล็ก ไม่มีเว้นวรรค เช่น `student`
   - ตอนพิมพ์รหัสผ่าน **หน้าจอจะไม่แสดงตัวอักษรเลย** เป็นเรื่องปกติ พิมพ์ให้ครบแล้วกด Enter
   - จำรหัสผ่านนี้ไว้ ใช้ทุกครั้งที่รันคำสั่ง `sudo`
6. ตรวจว่าเป็น WSL **เวอร์ชัน 2** โดยเปิด PowerShell ธรรมดาแล้วรัน

   ```powershell
   wsl -l -v
   ```

   ต้องเห็นบรรทัด `Ubuntu` ที่คอลัมน์ `VERSION` เป็น `2`

7. กลับมาที่หน้าต่าง **Ubuntu** แล้วติดตั้งเครื่องมือสร้าง virtual environment (ระบบจะถามรหัสผ่าน Ubuntu)

   ```bash
   sudo apt update
   sudo apt install -y python3-venv python3-pip
   ```

---

## 3. ตรวจเวอร์ชัน Python

> หน้าต่าง: **Ubuntu**

```bash
python3 --version
```

ผลลัพธ์ต้องเป็น 3.11 ถึง 3.14 เช่น `Python 3.12.3`

---

## 4. สร้างโฟลเดอร์งานและ virtual environment

> หน้าต่าง: **Ubuntu**

```bash
mkdir -p ~/sc677704-airflow/dags
cd ~/sc677704-airflow
python3 -m venv .venv
echo 'export AIRFLOW__CORE__LOAD_EXAMPLES=False' >> .venv/bin/activate
echo 'export AIRFLOW__CORE__DAGS_FOLDER="$(dirname "$VIRTUAL_ENV")/dags"' >> .venv/bin/activate
source .venv/bin/activate
pip install --upgrade pip
```

- วางข้อความในหน้าต่าง Ubuntu ด้วย **คลิกขวา** หรือ `Ctrl + Shift + V`
- **ไม่ต้องสร้างโฟลเดอร์ `bin` หรือ `activate` เอง** คำสั่ง `python3 -m venv .venv` สร้างไฟล์ `.venv/bin/activate` ไว้ให้แล้ว
- รันบรรทัด `echo` ทั้ง 2 บรรทัด **ครั้งเดียว** ตรวจผลได้ด้วยคำสั่งด้านล่าง ต้องเห็น 2 บรรทัดที่ขึ้นต้นด้วย `export`

  ```bash
  tail -2 .venv/bin/activate
  ```

- เมื่อ activate สำเร็จ บรรทัดคำสั่งจะเป็น `(.venv) username@ชื่อเครื่อง:~/sc677704-airflow$`

> [!TIP]
> สร้างโฟลเดอร์งานไว้ใน home ของ Ubuntu (`~/sc677704-airflow`) ตามใบงาน **อย่าสร้างไว้บนไดรฟ์ Windows** (`/mnt/c` หรือ `/mnt/d`) เพราะ venv บนไดรฟ์ Windows ทำงานช้ามากและมักติดปัญหาสิทธิ์ไฟล์

---

## 5. ติดตั้ง Airflow

> หน้าต่าง: **Ubuntu** (activate แล้ว)

คัดลอกทั้ง 4 บรรทัดไปรันตามลำดับ

```bash
AIRFLOW_VERSION=3.4.0
PYTHON_VERSION="$(python -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
CONSTRAINT_URL="https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-${PYTHON_VERSION}.txt"
pip install "apache-airflow==${AIRFLOW_VERSION}" --constraint "${CONSTRAINT_URL}"
```

ตรวจว่าติดตั้งสำเร็จ ต้องได้ `3.4.0`

```bash
airflow version
```

---

## 6. เตรียมฐานข้อมูลและเปิด Airflow

> หน้าต่าง: **Ubuntu** (activate แล้ว)

1. สร้างตารางฐานข้อมูล (ทำครั้งแรกครั้งเดียว) รอจนขึ้น `Database migration done!`

   ```bash
   airflow db migrate
   ```

2. เปิด Airflow แล้วรอ 10–20 วินาทีจนขึ้น `standalone | Airflow is ready`

   ```bash
   airflow standalone
   ```

   หน้าต่างนี้จะไม่กลับมาที่บรรทัดรับคำสั่ง และมีข้อความขึ้นทุก ๆ 5 วินาที เป็นอาการปกติ **ให้เปิดค้างไว้**

3. ดูรหัสผ่านของ `admin` โดยเปิดโปรแกรม **Ubuntu อีกหน้าต่าง** จาก Start แล้วรัน

   ```bash
   cat ~/airflow/simple_auth_manager_passwords.json.generated
   ```

   จะได้ `{"admin": "xxxxxxxxxxxxxxxx"}` ให้คัดลอกเฉพาะรหัสผ่านในเครื่องหมายคำพูด

4. เปิด **เบราว์เซอร์บน Windows** (Chrome, Edge หรือ Firefox) ไปที่ <http://localhost:8080> แล้วเข้าสู่ระบบด้วย username `admin` และรหัสผ่านจากข้อ 3

5. เมื่อเลิกใช้งาน กด `Ctrl + C` ในหน้าต่างที่รัน `airflow standalone`

---

## 7. สร้าง DAG แรก

### 7.1 ตรวจโฟลเดอร์ DAG

> หน้าต่าง: **Ubuntu หน้าต่างที่ 2**

```bash
cd ~/sc677704-airflow
source .venv/bin/activate
airflow config get-value core dags_folder
```

ผลต้องลงท้ายด้วย `/sc677704-airflow/dags`

### 7.2 สร้างไฟล์ `hello_etl.py`

เลือกวิธีใดวิธีหนึ่ง

| วิธี | ขั้นตอน |
| --- | --- |
| **ก. nano** (ง่ายที่สุด) | ในหน้าต่าง Ubuntu รัน `nano ~/sc677704-airflow/dags/hello_etl.py` วางโค้ดด้วยคลิกขวา กด `Ctrl + O` แล้ว Enter เพื่อบันทึก และกด `Ctrl + X` เพื่อออก |
| **ข. VS Code** | ติดตั้ง VS Code บน Windows และส่วนขยาย **WSL** จากนั้นในหน้าต่าง Ubuntu รัน `cd ~/sc677704-airflow` และ `code .` VS Code จะเปิดโฟลเดอร์งานโดยมุมซ้ายล่างขึ้น `WSL: Ubuntu` |
| **ค. File Explorer** | เปิด `\\wsl$\Ubuntu\home\<username>\sc677704-airflow\dags` (Windows 11 มีหัวข้อ **Linux** ที่แถบซ้าย) ถ้าใช้ Notepad ตอน Save ให้เลือก **Save as type: All files (\*.\*)** ไม่อย่างนั้นไฟล์จะกลายเป็น `hello_etl.py.txt` |

โค้ดของไฟล์ `hello_etl.py`

```python
import pendulum
from airflow.sdk import dag, task


@dag(
    schedule=None,
    start_date=pendulum.datetime(2026, 11, 1, tz="Asia/Bangkok"),
    catchup=False,
    tags=["sc677704"],
)
def hello_etl():
    @task
    def extract():
        return [12.5, 30.0, 7.5]

    @task
    def transform(values: list):
        return sum(values)

    @task
    def load(total: float):
        print(f"Total = {total}")

    load(transform(extract()))


hello_etl()
```

### 7.3 ทดสอบรัน

> หน้าต่าง: **Ubuntu หน้าต่างที่ 2**

```bash
airflow dags test hello_etl
```

ถ้าสำเร็จจะเห็น `Total = 50` และบรรทัดท้าย ๆ มี `state=success`

### 7.4 รันจากหน้าเว็บ

1. รีเฟรช <http://localhost:8080> แล้วเปิดเมนู **Dags** (อาจต้องรอ 1–2 นาทีให้ `hello_etl` ปรากฏ)
2. คลิก `hello_etl` แล้วกดปุ่ม **Trigger**
3. เมื่อ task ทั้ง 3 เป็นสีเขียว คลิก task `load` แล้วเปิดแท็บ **Logs** จะเห็นบรรทัด `Total = 50`

---

## 8. เก็บไฟล์ DAG เข้า repo รายวิชา (ไม่บังคับ)

ไฟล์ใน Ubuntu ไม่ได้อยู่ใน repo ของรายวิชาบน Windows ถ้าต้องการเก็บโค้ดไว้ใน repo ให้คัดลอกจากหน้าต่าง Ubuntu ไปที่โฟลเดอร์ `labs/sc677704-airflow/dags` ของ repo

```bash
cp ~/sc677704-airflow/dags/hello_etl.py "/mnt/d/<โฟลเดอร์ของ repo>/labs/sc677704-airflow/dags/"
```

ใน Ubuntu ไดรฟ์ `D:` คือ `/mnt/d` เช่น `D:\Work\my-repo` ใช้เป็น `/mnt/d/Work/my-repo` (ถ้าชื่อโฟลเดอร์มีเว้นวรรคต้องครอบ path ด้วย `"..."`) จากนั้น commit และ push จาก Windows ตามปกติ

---

## 9. ใช้งานครั้งถัดไป

> หน้าต่าง: **Ubuntu**

```bash
cd ~/sc677704-airflow
source .venv/bin/activate
airflow standalone
```

- คำสั่งอื่น ๆ ให้เปิด Ubuntu อีกหน้าต่าง แล้วรัน 2 บรรทัดแรกก่อนทุกครั้ง
- เลิกใช้งาน: กด `Ctrl + C` ในหน้าต่างที่รัน `airflow standalone`
- ถ้าต้องการคืนหน่วยความจำให้ Windows ให้ปิด Ubuntu ทุกหน้าต่าง แล้วรันใน PowerShell

  ```powershell
  wsl --shutdown
  ```

---

## 10. รายการตรวจสอบและสิ่งที่ต้องส่ง

- [ ] `wsl -l -v` แสดง Ubuntu เป็น VERSION 2
- [ ] `airflow version` แสดง `3.4.0`
- [ ] เข้าสู่ระบบที่ <http://localhost:8080> ได้
- [ ] `airflow dags test hello_etl` จบด้วย `state=success`
- [ ] เห็น `hello_etl` ในหน้าเว็บ และรันจากหน้าเว็บแล้ว task เป็นสีเขียวทั้ง 3 task
- [ ] เปิด log ของ task `load` แล้วเห็น `Total = 50`

**สิ่งที่ต้องส่ง** (ตามใบงานต้นฉบับข้อ 10) ภาพหน้าจอ 2 ภาพ ถ่ายบน Windows ด้วย `Win + Shift + S`

1. หน้าเว็บ Airflow ที่แสดง `hello_etl` รันสำเร็จ (task เป็นสีเขียวทั้ง 3 task)
2. หน้า log ของ task `load` ที่มีบรรทัด `Total = 50`

---

## 11. ปัญหาที่พบบ่อยบน Windows

| อาการ | สาเหตุและวิธีแก้ |
| --- | --- |
| `export` หรือ `source` is not recognized / `Access to the path '...\.venv\bin\activate' is denied` | พิมพ์คำสั่งของ Ubuntu ใน PowerShell ให้ทำข้อ 0 แล้วพิมพ์ใหม่ในหน้าต่าง Ubuntu |
| `wsl --install` แสดงแค่วิธีใช้คำสั่ง ไม่ติดตั้งอะไร | เครื่องมี WSL อยู่แล้วแต่ยังไม่มี Ubuntu ให้รัน `wsl --install -d Ubuntu` |
| เปิด Ubuntu ครั้งแรกแล้วขึ้น error `0x80370102` | Virtualization ปิดอยู่ ให้เปิด Intel VT-x หรือ AMD SVM ใน BIOS/UEFI แล้วรีสตาร์ท (ดูข้อ 1) |
| `wsl -l -v` แสดง VERSION เป็น `1` | แปลงเป็นเวอร์ชัน 2 ด้วย `wsl --set-version Ubuntu 2` ใน PowerShell |
| `python3 -m venv .venv` ขึ้น `ensurepip is not available` | ยังไม่ได้ติดตั้ง `python3-venv` ให้รัน `sudo apt install -y python3-venv` แล้วลบด้วย `rm -rf .venv` และทำข้อ 4 ใหม่ |
| ลืมรหัสผ่านตอนรัน `sudo` | เป็นรหัสผ่านของ Ubuntu ที่ตั้งในข้อ 2 ไม่ใช่รหัสผ่าน Windows |
| ไฟล์ DAG กลายเป็น `hello_etl.py.txt` | บันทึกด้วย Notepad โดยไม่ได้เลือก All files ให้เปลี่ยนชื่อไฟล์ และเปิด File Explorer → **View** → **Show** → **File name extensions** เพื่อดูนามสกุลไฟล์ |
| เปิด `localhost:8080` จาก Windows ไม่ได้ ทั้งที่ขึ้น `Airflow is ready` แล้ว | ลอง <http://127.0.0.1:8080> ถ้ายังไม่ได้ ให้กด `Ctrl + C` รัน `wsl --shutdown` ใน PowerShell แล้วเปิด Ubuntu และทำข้อ 9 ใหม่ |
| เครื่องช้า และ Task Manager แสดง `Vmmem` หรือ `VmmemWSL` ใช้หน่วยความจำมาก | คือ WSL ที่ยังทำงานอยู่ หยุด Airflow แล้วรัน `wsl --shutdown` ใน PowerShell |

ปัญหาเกี่ยวกับตัว Airflow เอง เช่น `database is locked` หรือไม่เห็น DAG ในหน้าเว็บ ดูตารางในใบงานต้นฉบับข้อ 9

---

## 12. ทางเลือก: ติดตั้ง Airflow ใน .venv บน Windows ด้วย Python

ใช้เมื่อต้องการ **เขียนและตรวจโค้ด DAG บน Windows** เช่น ให้ VS Code ช่วย autocomplete และเช็กว่าโค้ด import ได้ วิธีนี้ **ไม่ได้ทำให้ Airflow รันบน Windows ได้** ยังต้องใช้วิธี A เพื่อรัน DAG และถ่ายภาพหน้าจอส่งงาน

| ทำได้บน Windows | ทำไม่ได้บน Windows |
| --- | --- |
| `pip install apache-airflow` | `airflow version`, `airflow db migrate`, `airflow standalone`, `airflow dags test` (ขึ้น `No module named 'fcntl'`) |
| `from airflow.sdk import dag, task` และ autocomplete ใน VS Code | เปิดหน้าเว็บ `localhost:8080` |
| ตรวจว่าไฟล์ DAG สร้าง DAG และ task ได้ถูกต้อง | Trigger DAG และดู log |

> [!NOTE]
> ถ้า `.venv` หลักของ repo ติดตั้ง Airflow ตาม [README](../../README.md) ขั้นที่ 5 ไว้แล้ว ใช้ตัวนั้นได้เลย ข้ามไปข้อ 12.3

### 12.1 สร้างและเปิดใช้งาน .venv

> หน้าต่าง: **PowerShell** (ธรรมดา ไม่ต้อง Run as administrator)

เข้าโฟลเดอร์ `labs\sc677704-airflow` ของ repo แล้วรัน

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

- เมื่อ activate สำเร็จ บรรทัดคำสั่งจะเป็น `(.venv) PS ...\labs\sc677704-airflow>`
- venv บน Windows เก็บไฟล์ activate ไว้ที่ `.venv\Scripts\` **ไม่มีโฟลเดอร์ `bin`** และไม่ต้องสร้างเอง
- ถ้าใช้ Command Prompt ให้ activate ด้วย `.venv\Scripts\activate`
- ถ้า PowerShell ขึ้น *running scripts is disabled on this system* ให้รัน `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` ครั้งเดียว แล้ว activate ใหม่

### 12.2 ติดตั้ง Airflow

> หน้าต่าง: **PowerShell** (activate แล้ว)

คำสั่ง 4 บรรทัดเดียวกับข้อ 5 แต่เขียนแบบ PowerShell

```powershell
$AIRFLOW_VERSION = "3.4.0"
$PYTHON_VERSION = python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
$CONSTRAINT_URL = "https://raw.githubusercontent.com/apache/airflow/constraints-$AIRFLOW_VERSION/constraints-$PYTHON_VERSION.txt"
pip install "apache-airflow==$AIRFLOW_VERSION" --constraint $CONSTRAINT_URL
```

| Ubuntu (bash) | PowerShell |
| --- | --- |
| `AIRFLOW_VERSION=3.4.0` | `$AIRFLOW_VERSION = "3.4.0"` |
| `PYTHON_VERSION="$(python -c ...)"` | `$PYTHON_VERSION = python -c ...` |
| `${AIRFLOW_VERSION}` | `$AIRFLOW_VERSION` |

Python บน Windows ต้องเป็นเวอร์ชัน 3.11–3.14 ไม่อย่างนั้นจะขึ้น 404 เพราะไม่มีไฟล์ constraints ของเวอร์ชันนั้น

### 12.3 ตรวจการติดตั้ง

> หน้าต่าง: **PowerShell** (activate แล้ว)

```powershell
pip show apache-airflow
```

ต้องเห็น `Version: 3.4.0` จากนั้นตรวจว่า import ได้

```powershell
python -c "import airflow; from airflow.sdk import dag, task; print('Airflow', airflow.__version__)"
```

บรรทัดสุดท้ายต้องเป็น `Airflow 3.4.0` ข้อความ `RuntimeWarning: Airflow currently can be run on POSIX-compliant Operating Systems` ที่ขึ้นก่อนหน้าเป็นคำเตือนปกติบน Windows

### 12.4 ตรวจไฟล์ DAG ด้วย Python

บน Windows ใช้ `airflow dags test` ไม่ได้ จึงตรวจด้วย Python ว่าไฟล์สร้าง DAG ได้ถูกต้องแทน

1. บันทึกโค้ด `hello_etl.py` จากข้อ 7.2 ไว้ที่ `labs\sc677704-airflow\dags\hello_etl.py`
2. รันในโฟลเดอร์ `labs\sc677704-airflow`

   ```powershell
   python -W ignore -c "import runpy; d = runpy.run_path('dags/hello_etl.py')['hello_etl'](); print(d.dag_id, sorted(d.task_ids))"
   ```

   ต้องได้ `hello_etl ['extract', 'load', 'transform']` ถ้าโค้ดพิมพ์ผิด จะขึ้น error พร้อมเลขบรรทัดที่ผิด

3. นำไฟล์ไปรันจริงใน Ubuntu (วิธี A) โดยรันในหน้าต่าง Ubuntu

   ```bash
   cp "/mnt/d/<โฟลเดอร์ของ repo>/labs/sc677704-airflow/dags/hello_etl.py" ~/sc677704-airflow/dags/
   ```

### 12.5 ไม่ต้องตั้งค่า LOAD_EXAMPLES และ DAGS_FOLDER

ใบงานข้อ 4 เพิ่มบรรทัด `export AIRFLOW__CORE__LOAD_EXAMPLES=False` และ `AIRFLOW__CORE__DAGS_FOLDER` ลงใน `.venv/bin/activate` ค่าทั้งสองใช้ตอน **รัน** Airflow เท่านั้น บน Windows ไม่ได้รัน Airflow จึงไม่ต้องตั้ง และไม่ต้องสร้างโฟลเดอร์ `bin`

ถ้าต้องการตั้งค่าไว้ในหน้าต่าง PowerShell ที่เปิดอยู่ ใช้คำสั่งด้านล่าง ค่าจะหายไปเมื่อปิดหน้าต่าง

```powershell
$env:AIRFLOW__CORE__LOAD_EXAMPLES = "False"
```
