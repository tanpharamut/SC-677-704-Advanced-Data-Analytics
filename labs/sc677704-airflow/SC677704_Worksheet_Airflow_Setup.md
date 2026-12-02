# ใบงาน: ติดตั้ง Apache Airflow และรัน DAG แรก

**รายวิชา:** SC 677 704 การวิเคราะห์ข้อมูลขั้นสูง (Advanced Data Analytics)  
**ใช้ก่อนเรียน:** สัปดาห์ที่ 2 หัวข้อสายท่อข้อมูล (Data pipeline)  
**เวลาที่ใช้:** ประมาณ 30–45 นาที (Windows ที่ยังไม่มี WSL2 เผื่อเพิ่มอีก 30 นาที)  
**เวอร์ชันที่ใช้:** Apache Airflow 3.4.0

เมื่อทำใบงานนี้เสร็จ นักศึกษาจะมี Airflow ที่รันได้บนเครื่องของตนเอง และรัน DAG ตัวอย่างสำเร็จ 1 ตัว ให้ทำให้เสร็จ**ก่อน**เข้าเรียน เพราะคาบปฏิบัติการจะเริ่มเขียน DAG ทันที

---

## 1. สิ่งที่ต้องมีก่อนเริ่ม

| รายการ | ข้อกำหนด |
|--------|----------|
| ระบบปฏิบัติการ | macOS, Linux หรือ Windows ที่ติดตั้ง WSL2 แล้ว |
| Python | เวอร์ชัน 3.11, 3.12, 3.13 หรือ 3.14 |
| หน่วยความจำ | อย่างน้อย 4 GB |
| อินเทอร์เน็ต | ใช้ตอนติดตั้ง |

> **ผู้ใช้ Windows:** Airflow รันบน Windows โดยตรงไม่ได้ ต้องทำข้อ 2 ก่อน  
> **ผู้ใช้ macOS / Linux:** ข้ามไปข้อ 3 ได้เลย

---

## 2. เฉพาะ Windows: ติดตั้ง WSL2

1. เปิด **PowerShell** แบบ Run as administrator แล้วรัน

   ```powershell
   wsl --install
   ```

2. รีสตาร์ตเครื่อง
3. เปิดโปรแกรม **Ubuntu** ที่ติดตั้งมากับ WSL2 แล้วตั้งชื่อผู้ใช้และรหัสผ่านตามที่ระบบถาม
4. ในหน้าต่าง Ubuntu ติดตั้งเครื่องมือสำหรับสร้าง virtual environment

   ```bash
   sudo apt update
   sudo apt install -y python3-venv python3-pip
   ```

จากนี้ไป **ทุกคำสั่งในใบงานให้พิมพ์ในหน้าต่าง Ubuntu** ไม่ใช่ PowerShell หรือ Command Prompt

---

## 3. ตรวจเวอร์ชัน Python

```bash
python3 --version
```

ผลลัพธ์ต้องเป็น 3.11 ถึง 3.14 เช่น `Python 3.12.4` ถ้าต่ำกว่า 3.11 ให้ติดตั้ง Python รุ่นใหม่ก่อนทำต่อ

---

## 4. สร้างโฟลเดอร์งานและ virtual environment

```bash
mkdir -p ~/sc677704-airflow/dags
cd ~/sc677704-airflow
python3 -m venv .venv
echo 'export AIRFLOW__CORE__LOAD_EXAMPLES=False' >> .venv/bin/activate
echo 'export AIRFLOW__CORE__DAGS_FOLDER="$(dirname "$VIRTUAL_ENV")/dags"' >> .venv/bin/activate
source .venv/bin/activate
pip install --upgrade pip
```

- เมื่อ activate สำเร็จ จะเห็น `(.venv)` นำหน้าบรรทัดคำสั่ง
- บรรทัด `export AIRFLOW__CORE__LOAD_EXAMPLES=False` มีความสำคัญมาก เพราะช่วย**ปิดการโหลด DAG ตัวอย่าง 77 ไฟล์**ที่ติดมากับ Airflow หากไม่ปิด ตอนรันครั้งแรกฐานข้อมูล SQLite มักถูกล็อก (`database is locked`) จนเว็บพอร์ต 8080 เปิดไม่ขึ้น และหน้าจอ Terminal จะวิ่งไม่หยุด
- บรรทัด `export AIRFLOW__CORE__DAGS_FOLDER=...` กำหนดให้ Airflow อ่านไฟล์ DAG จากโฟลเดอร์ `dags` ที่อยู่ในโฟลเดอร์เดียวกับ `.venv` (ในใบงานนี้คือ `~/sc677704-airflow/dags`) แทนค่าเริ่มต้น `~/airflow/dags` โค้ดที่เขียนเองจะได้อยู่ในโฟลเดอร์งานโฟลเดอร์เดียว ส่วนไฟล์ระบบของ Airflow (ฐานข้อมูล log และรหัสผ่าน) ยังอยู่ที่ `~/airflow` เหมือนเดิม

> ทุกครั้งที่เปิด terminal ใหม่ ต้องรัน 2 บรรทัดนี้ก่อนใช้ Airflow
>
> ```bash
> cd ~/sc677704-airflow
> source .venv/bin/activate
> ```

---

## 5. ติดตั้ง Airflow

คัดลอกทั้ง 4 บรรทัดไปรันตามลำดับ

```bash
AIRFLOW_VERSION=3.4.0
PYTHON_VERSION="$(python -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')"
CONSTRAINT_URL="https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-${PYTHON_VERSION}.txt"
pip install "apache-airflow==${AIRFLOW_VERSION}" --constraint "${CONSTRAINT_URL}"
```

- ห้ามตัด `--constraint` ออก ไฟล์ constraint กำหนดเวอร์ชันของแพ็กเกจที่ Airflow ต้องใช้ ถ้าไม่ใส่มักติดตั้งไม่ผ่านหรือรันแล้ว error
- การติดตั้งใช้เวลาประมาณ 1–5 นาที ขึ้นกับความเร็วอินเทอร์เน็ต

ตรวจว่าติดตั้งสำเร็จ

```bash
airflow version
```

ต้องได้ผลลัพธ์ `3.4.0`

---

## 6. เตรียมฐานข้อมูลและเปิด Airflow

1. **สร้างตารางฐานข้อมูลเริ่มต้น (ทำครั้งแรกครั้งเดียว):**

   ```bash
   airflow db migrate
   ```

   รอจนขึ้นข้อความ `Database migration done!` (ขั้นตอนนี้ช่วยป้องกันไม่ให้โปรเซสย่อยแย่งกันสร้างฐานข้อมูลตอนเปิด Airflow ครั้งแรก)

2. **สั่งรัน Airflow:**

   ```bash
   airflow standalone
   ```

   คำสั่งนี้จะเปิดทุกส่วนของ Airflow (`scheduler`, `dag-processor`, `triggerer` และ `api-server`) ในหน้าต่างเดียว รอประมาณ 10–20 วินาทีจนเห็นข้อความ:

   ```text
   api-server | ... Uvicorn running on http://0.0.0.0:8080 (Press CTRL+C to quit)
   standalone | Airflow is ready
   ```

   > **ข้อควรทราบ:** หน้าต่าง Terminal ที่รัน `airflow standalone` **จะไม่เด้งกลับไปที่บรรทัดรับคำสั่ง `$`** และจะมีข้อความเช็กไฟล์ DAG (`dag-processor | ... Refreshing bundle dags-folder`) แสดงขึ้นมาทุก ๆ 5 วินาที ถือเป็นอาการปกติ ให้**ปล่อยหน้าต่างนี้เปิดค้างไว้** (ถ้าปิดหรือกด `Ctrl + C` ตัวเว็บ Airflow จะหยุดทำงานทันที)

3. **หารหัสผ่านสำหรับเข้าใช้งาน:**
   เปิด **แท็บหรือหน้าต่าง Terminal ใหม่** (ปล่อยหน้าต่างเดิมให้รัน Airflow ต่อไป) แล้วรันคำสั่งนี้เพื่อดูรหัสผ่านของ `admin`:

   ```bash
   cat ~/airflow/simple_auth_manager_passwords.json.generated
   ```

   จะได้ผลลัพธ์ในรูปแบบ `{"admin": "xxxxxxxxxxxxxxxx"}` ให้คัดลอกเฉพาะรหัสผ่านในเครื่องหมายคำพูดไว้

4. **เข้าหน้าเว็บ:** เปิดเบราว์เซอร์ไปที่ <http://localhost:8080> แล้วเข้าสู่ระบบด้วย
   - Username: `admin`
   - Password: รหัสผ่านที่ได้จากข้อ 3

5. **การหยุด Airflow (เมื่อเลิกใช้งานแล้วเท่านั้น):** กด `Ctrl + C` ในหน้าต่างที่รัน `airflow standalone`

---

## 7. สร้าง DAG แรก

Airflow อ่านไฟล์ DAG จากโฟลเดอร์ `~/sc677704-airflow/dags` ตามที่ตั้งค่าไว้ในข้อ 4

1. เปิด terminal หน้าต่างใหม่ (หน้าต่างเดิมยังรัน Airflow อยู่) แล้วตรวจว่า Airflow ใช้โฟลเดอร์ที่ถูกต้อง

   ```bash
   cd ~/sc677704-airflow
   source .venv/bin/activate
   airflow config get-value core dags_folder
   ```

   ต้องได้ผลลัพธ์ที่ลงท้ายด้วย `/sc677704-airflow/dags` ถ้าได้ `.../airflow/dags` แสดงว่ายังไม่ได้เพิ่มบรรทัด `AIRFLOW__CORE__DAGS_FOLDER` ในข้อ 4 ให้ดูข้อ 9

2. สร้างไฟล์ `~/sc677704-airflow/dags/hello_etl.py` ด้วยโปรแกรมแก้ไขข้อความที่ถนัด แล้วใส่โค้ดนี้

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

   DAG นี้มี 3 task ต่อกัน คือ `extract` ส่งรายการตัวเลขให้ `transform` รวมค่า แล้ว `load` พิมพ์ผลรวม

3. ทดสอบรันจาก terminal ในหน้าต่างที่ activate ไว้แล้วในขั้นที่ 1

   ```bash
   airflow dags test hello_etl
   ```

   ถ้าสำเร็จ จะเห็นข้อความ `Total = 50` และบรรทัดท้าย ๆ มี `state=success`

4. รันจากหน้าเว็บ
   - รีเฟรชหน้า <http://localhost:8080> แล้วเปิดเมนู **Dags** (อาจต้องรอ 1–2 นาทีให้ `hello_etl` ปรากฏ)
   - คลิกที่ `hello_etl` แล้วกดปุ่ม **Trigger**
   - เมื่อ task ทั้ง 3 เป็นสีเขียว ให้คลิกที่ task `load` แล้วเปิดแท็บ **Logs** จะเห็นบรรทัด `Total = 50`

---

## 8. รายการตรวจสอบ

- [ ] `airflow version` แสดง `3.4.0`
- [ ] เข้าสู่ระบบที่ <http://localhost:8080> ได้
- [ ] `airflow dags test hello_etl` จบด้วย `state=success`
- [ ] เห็น `hello_etl` ในหน้าเว็บ และรันจากหน้าเว็บแล้ว task เป็นสีเขียวทั้ง 3 task
- [ ] เปิด log ของ task `load` แล้วเห็น `Total = 50`

---

## 9. ปัญหาที่พบบ่อย

| อาการ | สาเหตุและวิธีแก้ |
|-------|------------------|
| `airflow: command not found` | ยังไม่ได้ activate ให้รัน `source .venv/bin/activate` ในโฟลเดอร์ `~/sc677704-airflow` |
| `pip install` แจ้งว่าไม่พบไฟล์ constraint (404) | เวอร์ชัน Python ไม่อยู่ในช่วง 3.11–3.14 ให้ตรวจด้วย `python3 --version` |
| หน้าจอ Terminal วิ่งไม่หยุด (`Refreshing bundle ...example-dags`) แต่เปิด `localhost:8080` ไม่ได้ | ลืมตั้งค่าปิด DAG ตัวอย่าง ทำให้ฐานข้อมูล SQLite ถูกล็อกตอนเริ่มต้น ให้กด `Ctrl + C` เพื่อหยุด แล้วรัน `export AIRFLOW__CORE__LOAD_EXAMPLES=False` ตามด้วย `airflow db migrate` และ `airflow standalone` ใหม่ |
| เปิด `localhost:8080` ไม่ได้ | Airflow ยังเปิดไม่เสร็จ (รอจนขึ้น `Uvicorn running on http://0.0.0.0:8080`) หรือหน้าต่างที่รัน `airflow standalone` ถูกปิดไปแล้ว |
| แจ้งว่า port 8080 ถูกใช้อยู่ | มีโปรแกรมอื่นใช้ port นี้ ให้ปิดโปรแกรมนั้น หรือมี Airflow อีกตัวรันค้างอยู่ |
| ไม่เห็น `hello_etl` ในหน้าเว็บ | ตรวจว่าไฟล์อยู่ใน `~/sc677704-airflow/dags` และนามสกุลเป็น `.py` จากนั้นรัน `airflow dags list-import-errors` เพื่อตรวจดูว่าพิมพ์โค้ดผิดหรือไม่ |
| `airflow config get-value core dags_folder` ได้ `.../airflow/dags` | ไม่ได้เพิ่มบรรทัด `DAGS_FOLDER` ในข้อ 4 ให้รันคำสั่ง `echo` บรรทัดนั้นในโฟลเดอร์ `~/sc677704-airflow` แล้ว `source .venv/bin/activate` ใหม่ จากนั้นกด `Ctrl + C` ในหน้าต่างที่รัน `airflow standalone` แล้วรันใหม่ในหน้าต่างที่ activate แล้ว |
| `ModuleNotFoundError: No module named 'airflow.sdk'` | ติดตั้ง Airflow รุ่นเก่ากว่า 3 ให้ลบโฟลเดอร์ `.venv` แล้วทำข้อ 4–5 ใหม่ |
| (Windows) พิมพ์คำสั่งแล้ว error ทุกบรรทัด | กำลังพิมพ์ใน PowerShell ให้เปลี่ยนไปพิมพ์ในหน้าต่าง Ubuntu |

---

## 10. สิ่งที่ต้องส่ง

ส่งภาพหน้าจอ 2 ภาพก่อนเข้าเรียนสัปดาห์ที่ 2

1. หน้าเว็บ Airflow ที่แสดง `hello_etl` รันสำเร็จ (task เป็นสีเขียวทั้ง 3 task)
2. หน้า log ของ task `load` ที่มีบรรทัด `Total = 50`

ถ้าติดตั้งไม่สำเร็จ ให้ส่งภาพหน้าจอข้อความ error มาแทน และแจ้งอาจารย์ผู้สอนก่อนวันเรียน

---

## หมายเหตุ

- การติดตั้งแบบ `airflow standalone` ใช้สำหรับการเรียนและทดลองบนเครื่องตนเองเท่านั้น ไม่เหมาะกับการใช้งานจริง เพราะรหัสผ่านถูกเก็บเป็นข้อความธรรมดาในไฟล์
- เอกสารอ้างอิง: [Airflow Quick Start](https://airflow.apache.org/docs/apache-airflow/stable/start.html) และ [Prerequisites](https://airflow.apache.org/docs/apache-airflow/stable/installation/prerequisites.html)
