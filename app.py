import csv
import io
import math
import json
import random
from flask import Flask, render_template, request, make_response

app = Flask(__name__)

@app.route('/', methods=['GET', 'POST'])
def index():
    # --- 全設定パラメータの取得（デフォルト値付き） ---
    cols = int(request.form.get('cols', 6))
    rows_count = int(request.form.get('rows_count', 6))
    empty_seats_str = request.form.get('empty_seats', "")
    fill_order = request.form.get('fill_order', 'horizontal') # 並べ方
    start_side = request.form.get('start_side', 'left')       # 開始位置
    paper_size = request.form.get('paper_size', 'A4')
    orientation = request.form.get('orientation', 'landscape')
    
    # --- データの復元 ---
    student_list = json.loads(request.form.get('current_data_json', '[]'))
    keep_list = json.loads(request.form.get('keep_data_json', '[]'))
    empty_indices = [int(x.strip()) for x in empty_seats_str.split(',') if x.strip().isdigit()]

    if request.method == 'POST':
        action = request.form.get('action')
        
        if action == 'random':
            all_students = student_list + keep_list
            random.shuffle(all_students)
            student_list, keep_list = all_students, []
        elif action == 'reset':
            all_students = student_list + keep_list
            student_list = sorted(all_students, key=lambda x: int(x[1]) if str(x[1]).isdigit() else 999)
            keep_list, empty_indices = [], []
        elif action == 'to_keep':
            t_idx_val, s_num_val = request.form.get('target_idx'), request.form.get('slot_num')
            if t_idx_val and s_num_val:
                s_idx, s_num = int(t_idx_val), int(s_num_val)
                if 0 <= s_idx < len(student_list):
                    keep_list.append(student_list.pop(s_idx))
                    if s_num not in empty_indices: empty_indices.append(s_num)
        elif action == 'from_keep':
            k_idx_val, s_num_val = request.form.get('keep_idx'), request.form.get('slot_num')
            if k_idx_val and s_num_val:
                k_idx, s_num = int(k_idx_val), int(s_num_val)
                if 0 <= k_idx < len(keep_list):
                    student = keep_list.pop(k_idx)
                    if s_num in empty_indices: empty_indices.remove(s_num)
                    student_list.append(student)
        elif action == 'swap':
            f_v, t_v = request.form.get('swap_from'), request.form.get('swap_to')
            if f_v and t_v:
                idx1, idx2 = int(f_v), int(t_v)
                if 0 <= idx1 < len(student_list) and 0 <= idx2 < len(student_list):
                    student_list[idx1], student_list[idx2] = student_list[idx2], student_list[idx1]
        elif action == 'clear':
            student_list, keep_list, empty_indices = [], [], []
        
        file = request.files.get('file')
        if file and file.filename.endswith('.csv'):
            stream = io.StringIO(file.stream.read().decode("utf-8-sig"), newline=None)
            raw = list(csv.reader(stream))[1:]
            student_list = [row for row in raw if len(row) >= 6]

    # --- グリッド構築ロジック ---
    total_slots = rows_count * cols
    final_seats = []
    s_ptr = 0
    for i in range(1, total_slots + 1):
        if i in empty_indices:
            final_seats.append({'data': [], 'idx': -1, 's_num': i})
        elif s_ptr < len(student_list):
            final_seats.append({'data': student_list[s_ptr], 'idx': s_ptr, 's_num': i})
            s_ptr += 1
        else:
            final_seats.append({'data': [], 'idx': -1, 's_num': i})

    grid = [[{'data': [], 'idx': -1, 's_num': 0} for _ in range(cols)] for _ in range(rows_count)]
    for idx, seat in enumerate(final_seats):
        if fill_order == 'horizontal':
            r, c_raw = idx // cols, idx % cols
        else:
            c_raw, r = idx // rows_count, idx % rows_count
        c = (cols - 1 - c_raw) if start_side == 'right' else c_raw
        if r < rows_count and c < cols:
            grid[r][c] = seat

    return render_template('index.html', rows=grid, cols=cols, rows_count=rows_count,
                           empty_seats=", ".join(map(str, sorted(list(set(empty_indices))))), 
                           fill_order=fill_order, start_side=start_side, 
                           paper_size=paper_size, orientation=orientation,
                           current_data_json=json.dumps(student_list, ensure_ascii=False),
                           keep_data_json=json.dumps(keep_list, ensure_ascii=False),
                           keep_list=keep_list)

@app.route('/download_template')
def download_template():
    output = io.StringIO()
    output.write('\ufeff')
    writer = csv.writer(output)
    writer.writerow(['組', '番号', '姓', '名', '姓フリガナ', '名フリガナ'])
    writer.writerow(['1', '5', '米澤', '太郎', 'よねざわ', 'たろう'])
    res = make_response(output.getvalue())
    res.headers["Content-Disposition"] = "attachment; filename=seki_template.csv"
    res.headers["Content-type"] = "text/csv"
    return res

if __name__ == '__main__':
    app.run(debug=True)