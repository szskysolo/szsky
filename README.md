# កាលវិភាគ - ការិយាល័យតំណាង អ.ដ.ក ប្រចាំខេត្តមណ្ឌលគិរី

A daily schedule management web application.

## 🚀 Deploy លើ Vercel (ឥតគិតថ្លៃ)

### វិធីទី 1: ប្រើ Vercel CLI (ងាយស្រួលបំផុត)

**ជំហានទី 1: តំឡើង Vercel CLI**
```bash
npm install -g vercel
```

**ជំហានទី 2: Login ទៅ Vercel**
```bash
vercel login
```

**ជំហានទី 3: Deploy**
```bash
vercel --prod
```

### វិធីទី 2: ប្រើ GitHub + Vercel Dashboard

1. ដាក់កូដឡើង GitHub
2. ចូលទៅ [vercel.com](https://vercel.com)
3. ចុច **Add New Project**
4. ភ្ជាប់ GitHub Repository
5. ចុច **Deploy**

---

## 📁 រចនាសម្ព័ន្ធគម្រោង

```
app.py              - Flask app (សម្រាប់ local development)
api/schedules.py    - Vercel Serverless API
index.html          - Frontend UI (static)
templates/index.html - Frontend UI (Flask)
requirements.txt    - Python dependencies
vercel.json         - Vercel configuration
.gitignore          - Git ignore rules
```

## 💻 Local Development

**សម្រាប់ Flask (Local):**
```bash
python app.py
```
បើក: http://localhost:5000

**សម្រាប់ Vercel (Local Testing):**
```bash
vercel dev
```

## ✨ មុខងារ

- ➕ បន្ថែម/កែ/លុប កាលវិភាគ
- 👥 ជ្រើសរើសឈ្មោះពី dropdown
- 🕐 ម៉ោង 24h selector
- 🔍 ស្វែងរកតាមកាលបរិច្ឆេទ
- 📥 ទាញយកទិន្នន័យ CSV (មានភាសាខ្មែរ)
- 🌐 ចូលប្រើជាសាធារណៈ (មិនត្រូវការ login)

## ⚠️ ចំណាំអំពី Vercel

Vercel ប្រើ **Serverless Functions** ដែលមានន័យថា៖
- Database SQLite រក្សាទុកក្នុង `/tmp/` (នឹងលុបនៅពេល redeploy)
- សម្រាប់ production ពិតប្រាកដ គួរប្រើ PostgreSQL/Supabase
