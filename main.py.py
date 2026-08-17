import flet as ft
import sqlite3
from datetime import datetime

# 1. تجهيز قاعدة البيانات
conn = sqlite3.connect("workers_full.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
    CREATE TABLE IF NOT EXISTS workers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        daily_rate REAL NOT NULL
    )
""")

cursor.execute("""
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        worker_id INTEGER,
        type TEXT NOT NULL,
        amount REAL NOT NULL,
        date TEXT NOT NULL,
        notes TEXT,
        FOREIGN KEY (worker_id) REFERENCES workers (id) ON DELETE CASCADE
    )
""")
conn.commit()

def main(page: ft.Page):
    page.scroll = ft.ScrollMode.AUTO
    page.title = "نظام إدارة وعمليات العمال"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 20

    # عناصر إدخال العمال والمعاملات
    name_in = ft.TextField(label="اسم العامل", width=300)
    rate_in = ft.TextField(label="الأجر اليومي (ج.م)", width=300, keyboard_type=ft.KeyboardType.NUMBER)
    worker_dropdown = ft.Dropdown(label="اختر العامل", width=300)
    
    type_dropdown = ft.Dropdown(
        label="نوع الحركة",
        width=300,
        options=[
            ft.dropdown.Option("تسجيل يوم عمل"),
            ft.dropdown.Option("سُلفة"),
            ft.dropdown.Option("خصم"),
            ft.dropdown.Option("زيادة / مكافأة"),
        ]
    )
    amount_in = ft.TextField(label="المبلغ / القيمة (ج.م)", width=300, keyboard_type=ft.KeyboardType.NUMBER)
    notes_in = ft.TextField(label="ملاحظات", width=300)
    
    # عناصر تعديل بيانات العامل
    edit_worker_dropdown = ft.Dropdown(label="اختر العامل للتعديل/الحذف", width=300)
    edit_name_in = ft.TextField(label="الاسم الجديد", width=300)
    edit_rate_in = ft.TextField(label="اليومية الجديدة", width=300, keyboard_type=ft.KeyboardType.NUMBER)

    msg_text = ft.Text(value="", color=ft.Colors.BLUE_700, weight=ft.FontWeight.BOLD)

    # جدول ملخص العمال الشامل
    data_table = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("اسم العامل", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("اليومية", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("أيام العمل", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("إجمالي السُلف", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("إجمالي الخصم", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("إجمالي الزيادة", weight=ft.FontWeight.BOLD)),
            ft.DataColumn(ft.Text("صافي القبض", weight=ft.FontWeight.BOLD)),
        ],
        rows=[]
    )

    history_list = ft.Column()

    def update_dropdowns():
        cursor.execute("SELECT id, name FROM workers")
        workers = cursor.fetchall()
        options = [ft.dropdown.Option(key=str(w[0]), text=w[1]) for w in workers]
        worker_dropdown.options = options
        edit_worker_dropdown.options = options
        page.update()

    def load_table_summary():
        data_table.rows.clear()
        cursor.execute("SELECT id, name, daily_rate FROM workers")
        workers = cursor.fetchall()

        for w in workers:
            w_id, w_name, rate = w[0], w[1], w[2]
            cursor.execute("SELECT type, amount FROM transactions WHERE worker_id=?", (w_id,))
            txs = cursor.fetchall()

            work_days = sum(1 for t in txs if t[0] == "تسجيل يوم عمل")
            solfa = sum(t[1] for t in txs if t[0] == "سُلفة")
            khashm = sum(t[1] for t in txs if t[0] == "خصم")
            zeyada = sum(t[1] for t in txs if t[0] == "زيادة / مكافأة")

            earned = work_days * rate
            net = earned + zeyada - khashm - solfa

            data_table.rows.append(
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(w_name, weight=ft.FontWeight.BOLD)),
                        ft.DataCell(ft.Text(f"{rate} ج.م")),
                        ft.DataCell(ft.Text(f"{work_days} يوم")),
                        ft.DataCell(ft.Text(f"{solfa} ج.م", color=ft.Colors.RED_600)),
                        ft.DataCell(ft.Text(f"{khashm} ج.م", color=ft.Colors.RED_600)),
                        ft.DataCell(ft.Text(f"{zeyada} ج.م", color=ft.Colors.GREEN_600)),
                        ft.DataCell(ft.Text(f"{net} ج.م", weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_800)),
                    ]
                )
            )
        page.update()

    def delete_transaction(tx_id):
        cursor.execute("DELETE FROM transactions WHERE id=?", (tx_id,))
        conn.commit()
        msg_text.value = "تم حذف الحركة بنجاح!"
        load_history()
        load_table_summary()

    def load_history():
        history_list.controls.clear()
        cursor.execute("""
            SELECT transactions.id, workers.name, transactions.type, transactions.amount, transactions.date, transactions.notes
            FROM transactions
            JOIN workers ON transactions.worker_id = workers.id
            ORDER BY transactions.id DESC
        """)
        rows = cursor.fetchall()
        for r in rows:
            tx_id = r[0]
            is_negative = r[2] in ["سُلفة", "خصم"]
            icon_color = ft.Colors.RED_500 if is_negative else ft.Colors.GREEN_500
            
            history_list.controls.append(
                ft.Container(
                    content=ft.ListTile(
                        leading=ft.Icon(ft.Icons.MONEY, color=icon_color),
                        title=ft.Text(f"{r[1]} - {r[2]}: {r[3]} ج.م", weight=ft.FontWeight.BOLD),
                        subtitle=ft.Text(f"التاريخ: {r[4]} | ملاحظات: {r[5]}"),
                        trailing=ft.IconButton(
                            icon=ft.Icons.DELETE,
                            icon_color=ft.Colors.RED_700,
                            tooltip="حذف الحركة",
                            on_click=lambda e, id=tx_id: delete_transaction(id)
                        )
                    ),
                    bgcolor=ft.Colors.RED_50 if is_negative else ft.Colors.GREEN_50,
                    border_radius=8,
                    margin=2
                )
            )
        page.update()

    def add_worker(e):
        if name_in.value and rate_in.value:
            cursor.execute("INSERT INTO workers (name, daily_rate) VALUES (?, ?)", (name_in.value, float(rate_in.value)))
            conn.commit()
            msg_text.value = f"تم تسجيل العامل: {name_in.value}"
            name_in.value = ""
            rate_in.value = ""
            update_dropdowns()
            load_table_summary()
        page.update()

    def add_transaction(e):
        if worker_dropdown.value and type_dropdown.value:
            amount = float(amount_in.value) if amount_in.value else 0.0
            today = datetime.now().strftime("%Y-%m-%d %H:%M")
            cursor.execute(
                "INSERT INTO transactions (worker_id, type, amount, date, notes) VALUES (?, ?, ?, ?, ?)",
                (int(worker_dropdown.value), type_dropdown.value, amount, today, notes_in.value or "بدون ملاحظات")
            )
            conn.commit()
            msg_text.value = "تم تسجيل الحركة وتحديث البيانات!"
            amount_in.value = ""
            notes_in.value = ""
            load_history()
            load_table_summary()
        else:
            msg_text.value = "يرجى اختيار العامل ونوع الحركة!"
        page.update()

    def clear_all_history(e):
        cursor.execute("DELETE FROM transactions")
        conn.commit()
        msg_text.value = "تم مسح جميع الحركات بنجاح!"
        load_history()
        load_table_summary()

    def update_worker_info(e):
        if edit_worker_dropdown.value:
            w_id = int(edit_worker_dropdown.value)
            if edit_name_in.value:
                cursor.execute("UPDATE workers SET name=? WHERE id=?", (edit_name_in.value, w_id))
            if edit_rate_in.value:
                cursor.execute("UPDATE workers SET daily_rate=? WHERE id=?", (float(edit_rate_in.value), w_id))
            conn.commit()
            msg_text.value = "تم تعديل بيانات العامل بنجاح!"
            edit_name_in.value = ""
            edit_rate_in.value = ""
            update_dropdowns()
            load_table_summary()
            load_history()
        page.update()

    def delete_worker(e):
        if edit_worker_dropdown.value:
            w_id = int(edit_worker_dropdown.value)
            cursor.execute("DELETE FROM transactions WHERE worker_id=?", (w_id,))
            cursor.execute("DELETE FROM workers WHERE id=?", (w_id,))
            conn.commit()
            msg_text.value = "تم حذف العامل وجميع حسابه بنجاح!"
            edit_name_in.value = ""
            edit_rate_in.value = ""
            update_dropdowns()
            load_table_summary()
            load_history()
        page.update()

    # بناء الصفحة عمودياً بشكل آمن تماماً
    page.add(
        ft.Column(
            controls=[
                ft.Text("1. إضافة عامل جديد", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                name_in,
                rate_in,
                ft.ElevatedButton(content=ft.Text("حفظ العامل"), on_click=add_worker),
                ft.Divider(),

                ft.Text("✏️ تعديل بيانات عامل أو حذفه", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.ORANGE_900),
                edit_worker_dropdown,
                edit_name_in,
                edit_rate_in,
                ft.ElevatedButton(content=ft.Text("تعديل البيانات"), on_click=update_worker_info),
                ft.ElevatedButton(content=ft.Text("حذف العامل نهائياً"), color=ft.Colors.RED_700, on_click=delete_worker),
                ft.Divider(),
                
                ft.Text("2. تسجيل (حضور يومي / سُلفة / خصم / زيادة)", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                worker_dropdown,
                type_dropdown,
                amount_in,
                notes_in,
                ft.ElevatedButton(content=ft.Text("تسجيل الحركة وتحديث الجدول"), on_click=add_transaction),
                msg_text,
                ft.Divider(),

                ft.Text("📊 جدول ملخص حسابات وقبض جميع العمال", size=20, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                ft.Row(
                    controls=[data_table],
                    scroll=ft.ScrollMode.AUTO
                ),
                ft.Divider(),

                ft.Text("📋 سجل الحركات بالتفصيل والتواريخ", size=18, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_900),
                ft.ElevatedButton(content=ft.Text("مسح السجل بالكامل"), color=ft.Colors.RED_700, on_click=clear_all_history),
                history_list
            ], 
            spacing=10
        )
    )

    update_dropdowns()
    load_table_summary()
    load_history()

ft.app(target=main, view=ft.AppView.WEB_BROWSER, port=8550)