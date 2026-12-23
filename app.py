import json
import os
from datetime import datetime
from flask import Flask, render_template_string, request, redirect, url_for, jsonify # pyright: ignore[reportMissingImports]

app = Flask(__name__)
DATA_FILE = "submissions.json"

# Sample scholarship catalog (customize with real schemes/portals as needed)
SCHOLARSHIPS = [
    {
        "id": "sch-1",
        "name": "Merit-Cum-Means Academic Excellence Grant",
        "provider": "National Education Trust",
        "amount": "₹50,000 / year",
        "min_10th": 75.0,
        "min_12th": 80.0,
        "max_income": 600000,
        "communities": ["All", "General", "OBC", "BC", "MBC", "SC", "ST", "EWS"],
        "departments": ["All", "Engineering", "Computer Science", "Commerce", "Arts", "Science", "Medical"],
        "courses": ["All", "B.Tech", "B.E.", "B.Sc", "B.Com", "BA", "MBBS"],
        "parent_occupation_focus": "Any",
        "deadline": "2026-11-30",
        "description": "Supports high-performing students from middle- and lower-income households across degree programs.",
        "official_url": "https://scholarships.gov.in",
        "gov_verified": True,
        "required_documents": [
            "Income Certificate",
            "Community Certificate",
            "Aadhaar Card",
            "10th & 12th Marksheets",
            "Bank Passbook",
        ],
        "renewal_months_after_award": 12,
    },
    {
        "id": "sch-2",
        "name": "First-Generation & Marginalized Community Uplift Scholarship",
        "provider": "Inclusive Higher Ed Foundation",
        "amount": "₹75,000 / year",
        "min_10th": 60.0,
        "min_12th": 65.0,
        "max_income": 450000,
        "communities": ["OBC", "BC", "MBC", "SC", "ST", "EWS"],
        "departments": ["All", "Engineering", "Computer Science", "Science", "Arts", "Commerce"],
        "courses": ["All", "B.Tech", "B.E.", "B.Sc", "BCA", "B.Com", "BA"],
        "parent_occupation_focus": "Farming, Daily Wage, Artisans, Small Business, Unemployed",
        "deadline": "2026-12-15",
        "description": "Designed for students from eligible communities and modest family income brackets pursuing undergraduate degrees.",
    },
    {
        "id": "sch-3",
        "name": "STEM & Tech Future Innovators Fellowship",
        "provider": "TechSkills Council",
        "amount": "₹1,00,000 / year",
        "min_10th": 85.0,
        "min_12th": 85.0,
        "max_income": 800000,
        "communities": ["All", "General", "OBC", "BC", "MBC", "SC", "ST", "EWS"],
        "departments": ["Engineering", "Computer Science", "Information Technology", "Data Science", "Science"],
        "courses": ["B.Tech", "B.E.", "B.Sc", "BCA"],
        "parent_occupation_focus": "Any",
        "deadline": "2026-10-31",
        "description": "Covers tuition support, mentorship, and lab project stipends for strong STEM students.",
    },
    {
        "id": "sch-4",
        "name": "Rural & Agrarian Family Support Bursary",
        "provider": "Rural Development Welfare Board",
        "amount": "₹40,000 / year",
        "min_10th": 55.0,
        "min_12th": 60.0,
        "max_income": 350000,
        "communities": ["All", "General", "OBC", "BC", "MBC", "SC", "ST", "EWS"],
        "departments": ["All", "Engineering", "Agriculture", "Science", "Commerce", "Arts"],
        "courses": ["All", "B.Tech", "B.E.", "B.Sc", "B.Com", "BA"],
        "parent_occupation_focus": "Farmer, Agriculture, Laborer, Daily Wage, Weaver, Fisherman",
        "description": "Assists college students whose parents work in agriculture, skilled trades, or daily-wage labor.",
        "deadline": "2026-12-22",
    },
    {
        "id": "sch-5",
        "name": "Need-Based College Retention Aid",
        "provider": "Student Welfare Alliance",
        "amount": "₹30,000 / year",
        "min_10th": 50.0,
        "min_12th": 50.0,
        "max_income": 250000,
        "communities": ["All", "General", "OBC", "BC", "MBC", "SC", "ST", "EWS"],
        "departments": ["All"],
        "courses": ["All"],
        "parent_occupation_focus": "Any",
        "deadline": "2027-02-28",
        "description": "Helps low-income students stay enrolled and cover books, exam fees, and commute costs.",
    },
]


def load_submissions():
    if not os.path.exists(DATA_FILE):
        return []
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return []


def save_submission(record):
    submissions = load_submissions()
    submissions.insert(0, record)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(submissions, f, indent=2, ensure_ascii=False)
from datetime import date, datetime

def enrich_scholarship_dates(sch):
    item = dict(sch)
    today = date.today()
    deadline_str = item.get("deadline", "")
    try:
        dl = datetime.strptime(deadline_str, "%Y-%m-%d").date()
        days_left = (dl - today).days
    except ValueError:
        days_left = None

    item["days_left"] = days_left
    if days_left is None:
        item["deadline_alert"] = "No deadline"
    elif days_left < 0:
        item["deadline_alert"] = f"Expired ({abs(days_left)} days ago)"
    elif days_left == 0:
        item["deadline_alert"] = "Closing Today"
    elif days_left <= 15:
        item["deadline_alert"] = f"Urgent: {days_left} days left"
    else:
        item["deadline_alert"] = f"{days_left} days left"
    return item

def evaluate_scholarships(profile):
    """Evaluate each scholarship and return sorted matches with reasons and match score."""
    mark_10 = float(profile["mark_10th"])
    mark_12 = float(profile["mark_12th"])
    income = float(profile["annual_income"])
    community = profile["community"].strip()
    department = profile["department"].strip()
    course = profile["course"].strip()
    father_occ = profile["father_occupation"].strip().lower()
    mother_occ = profile["mother_occupation"].strip().lower()
    combined_occ = f"{father_occ} {mother_occ}"

    results = []
    for sch in SCHOLARSHIPS:
        reasons = []
        gaps = []
        score = 0

        # 1. 10th % check
        if mark_10 >= sch["min_10th"]:
            score += 20
            reasons.append(f"10th ({mark_10}%) meets minimum {sch['min_10th']}%")
        else:
            gaps.append(f"10th mark ({mark_10}%) is below {sch['min_10th']}%")

        # 2. 12th % check
        if mark_12 >= sch["min_12th"]:
            score += 25
            reasons.append(f"12th ({mark_12}%) meets minimum {sch['min_12th']}%")
        else:
            gaps.append(f"12th mark ({mark_12}%) is below {sch['min_12th']}%")

        # 3. Income check
        if income <= sch["max_income"]:
            score += 25
            reasons.append(f"Annual income (₹{income:,.0f}) is within ₹{sch['max_income']:,.0f}")
        else:
            gaps.append(f"Annual income (₹{income:,.0f}) exceeds ₹{sch['max_income']:,.0f}")

        # 4. Community check
        allowed_comms = [c.lower() for c in sch["communities"]]
        if "all" in allowed_comms or community.lower() in allowed_comms:
            score += 15
            reasons.append(f"Community ({community or 'Not specified'}) eligible")
        else:
            gaps.append(f"Community ({community}) not in target list")

        # 5. Department & Course check
        allowed_depts = [d.lower() for d in sch["departments"]]
        allowed_courses = [c.lower() for c in sch["courses"]]
        dept_ok = "all" in allowed_depts or any(d in department.lower() or department.lower() in d for d in allowed_depts if d != "all")
        course_ok = "all" in allowed_courses or any(c in course.lower() or course.lower() in c for c in allowed_courses if c != "all")

        if dept_ok and course_ok:
            score += 15
            reasons.append(f"Matches {course} / {department}")
        else:
            if not dept_ok:
                gaps.append(f"Department ({department}) not targeted")
            if not course_ok:
                gaps.append(f"Course ({course}) not targeted")

        # Bonus note if parent occupation aligns with focus keywords
        focus = sch.get("parent_occupation_focus", "Any")
        if focus != "Any":
            keywords = [k.strip().lower() for k in focus.split(",")]
            if any(k in combined_occ for k in keywords):
                reasons.append("Parent occupation aligns with scheme focus")

        eligible = len(gaps) == 0
        results.append({
            **sch,
            "eligible": eligible,
            "match_score": min(score, 100),
            "reasons": reasons,
            "gaps": gaps,
        })

    results.sort(key=lambda x: (x["eligible"], x["match_score"]), reverse=True)
    return results


HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Student Scholarship Finder</title>
  <style>
    :root {
      --bg: #f4f7fb;
      --card: #ffffff;
      --primary: #1d4ed8;
      --primary-dark: #1e40af;
      --text: #0f172a;
      --muted: #64748b;
      --border: #e2e8f0;
      --success-bg: #dcfce7;
      --success-text: #166534;
      --warn-bg: #fef9c3;
      --warn-text: #854d0e;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.5;
    }
    header {
      background: linear-gradient(135deg, #1e3a8a, #2563eb);
      color: #fff;
      padding: 28px 20px;
    }
    .container {
      max-width: 1140px;
      margin: 0 auto;
      padding: 24px 16px 48px;
    }
    h1 { margin: 0 0 6px; font-size: 1.8rem; }
    .subtitle { margin: 0; opacity: 0.9; font-size: 0.98rem; }
    .grid-main {
      display: grid;
      grid-template-columns: 1.15fr 0.85fr;
      gap: 24px;
      align-items: start;
    }
    @media (max-width: 900px) {
      .grid-main { grid-template-columns: 1fr; }
    }
    .card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 20px;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.04);
      margin-bottom: 20px;
    }
    .card h2 {
      margin: 0 0 14px;
      font-size: 1.2rem;
      border-bottom: 1px solid var(--border);
      padding-bottom: 8px;
    }
    .form-grid {
      display: grid;
      grid-template-columns: repeat(2, 1fr);
      gap: 14px;
    }
    @media (max-width: 600px) {
      .form-grid { grid-template-columns: 1fr; }
    }
    .full { grid-column: 1 / -1; }
    label {
      display: block;
      font-size: 0.85rem;
      font-weight: 600;
      margin-bottom: 5px;
      color: #334155;
    }
    input, select, textarea {
      width: 100%;
      padding: 9px 11px;
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      font-size: 0.95rem;
      background: #fff;
    }
    input:focus, select:focus, textarea:focus {
      outline: 2px solid #93c5fd;
      border-color: var(--primary);
    }
    .btn {
      background: var(--primary);
      color: #fff;
      border: none;
      padding: 11px 18px;
      border-radius: 8px;
      font-size: 0.98rem;
      font-weight: 600;
      cursor: pointer;
    }
    .btn:hover { background: var(--primary-dark); }
    .btn-secondary {
      background: #e2e8f0;
      color: #1e293b;
      text-decoration: none;
      display: inline-block;
      padding: 8px 12px;
      border-radius: 8px;
      font-size: 0.85rem;
      font-weight: 600;
      margin-left: 8px;
    }
    .sch-card {
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 16px;
      margin-bottom: 14px;
      background: #fafcff;
    }
    .sch-top {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      align-items: flex-start;
      flex-wrap: wrap;
    }
    .badge {
      display: inline-block;
      padding: 3px 10px;
      border-radius: 999px;
      font-size: 0.78rem;
      font-weight: 700;
    }
    .badge-ok { background: var(--success-bg); color: var(--success-text); }
    .badge-partial { background: var(--warn-bg); color: var(--warn-text); }
    .meta { color: var(--muted); font-size: 0.86rem; margin: 6px 0; }
    ul.compact { margin: 8px 0 0; padding-left: 18px; font-size: 0.88rem; }
    .filter-bar {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin-bottom: 14px;
    }
    .filter-btn {
      border: 1px solid #cbd5e1;
      background: #fff;
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 0.84rem;
      cursor: pointer;
    }
    .filter-btn.active {
      background: var(--primary);
      color: #fff;
      border-color: var(--primary);
    }
    .saved-item {
      border-bottom: 1px solid var(--border);
      padding: 10px 0;
      font-size: 0.9rem;
    }
    .saved-item:last-child { border-bottom: none; }
    .small { font-size: 0.82rem; color: var(--muted); }
  </style>
</head>
<body>
  <header>
    <div class="container" style="padding-top:0;padding-bottom:0;">
      <h1>Student Scholarship Finder</h1>
      <p class="subtitle">Enter academic, family, and course details to check scholarship eligibility and save student profiles.</p>
    </div>
  </header>

  <div class="container">
    <div class="grid-main">
      <!-- Left: Student Form -->
      <div class="card">
        <h2>Student Details & Eligibility Check</h2>
        <form method="POST" action="{{ url_for('index') }}">
          <div class="form-grid">
            <div>
              <label for="student_name">Student Name *</label>
              <input id="student_name" name="student_name" required value="{{ form.student_name or '' }}" placeholder="e.g., Ananya Sharma" />
            </div>

            <div>
              <label for="community">Community / Category *</label>
              <select id="community" name="community" required>
                {% for c in ["General", "OBC", "BC", "MBC", "SC", "ST", "EWS"] %}
                  <option value="{{ c }}" {% if form.community == c %}selected{% endif %}>{{ c }}</option>
                {% endfor %}
              </select>
            </div>

            <div>
              <label for="mark_10th">10th Mark Percentage (%) *</label>
              <input id="mark_10th" name="mark_10th" type="number" step="0.01" min="0" max="100" required value="{{ form.mark_10th or '' }}" placeholder="e.g., 88.5" />
            </div>

            <div>
              <label for="mark_12th">12th Mark Percentage (%) *</label>
              <input id="mark_12th" name="mark_12th" type="number" step="0.01" min="0" max="100" required value="{{ form.mark_12th or '' }}" placeholder="e.g., 84.0" />
            </div>

            <div>
              <label for="annual_income">Annual Family Income (₹) *</label>
              <input id="annual_income" name="annual_income" type="number" min="0" step="1000" required value="{{ form.annual_income or '' }}" placeholder="e.g., 300000" />
            </div>

            <div>
              <label for="course">Course *</label>
              <input id="course" name="course" required value="{{ form.course or '' }}" placeholder="e.g., B.Tech, B.Sc, B.Com" />
            </div>

            <div>
              <label for="department">Department *</label>
              <input id="department" name="department" required value="{{ form.department or '' }}" placeholder="e.g., Computer Science, Commerce" />
            </div>

            <div>
              <label for="college_name">College Name *</label>
              <input id="college_name" name="college_name" required value="{{ form.college_name or '' }}" placeholder="e.g., Anna University" />
            </div>

            <div>
              <label for="father_occupation">Father's Occupation *</label>
              <input id="father_occupation" name="father_occupation" required value="{{ form.father_occupation or '' }}" placeholder="e.g., Farmer, Teacher, Driver" />
            </div>

            <div>
              <label for="mother_occupation">Mother's Occupation *</label>
              <input id="mother_occupation" name="mother_occupation" required value="{{ form.mother_occupation or '' }}" placeholder="e.g., Homemaker, Nurse, Tailor" />
            </div>

            <div class="full">
              <label for="other_features">Other Features / Notes (Disability, First-Gen, Sports, Hostel, etc.)</label>
              <textarea id="other_features" name="other_features" rows="2" placeholder="Optional: First-generation graduate, state domicile, sports quota, etc.">{{ form.other_features or '' }}</textarea>
            </div>

            <div class="full">
              <button type="submit" class="btn">Find Matching Scholarships</button>
              <a href="{{ url_for('index') }}" class="btn-secondary">Reset</a>
            </div>
          </div>
        </form>
      </div>

      <!-- Right: Saved Profiles -->
      <div class="card">
        <h2>Saved Student Profiles ({{ submissions|length }})</h2>
        {% if submissions %}
          {% for sub in submissions[:8] %}
            <div class="saved-item">
              <strong>{{ sub.student_name }}</strong> — <span class="small">{{ sub.course }} ({{ sub.department }})</span><br/>
              <span class="small">
                College: {{ sub.college_name }} | 10th: {{ sub.mark_10th }}% | 12th: {{ sub.mark_12th }}% |
                Community: {{ sub.community }} | Income: ₹{{ "{:,.0f}".format(sub.annual_income|float) }}
              </span><br/>
              <span class="small">
                Parents: {{ sub.father_occupation }} / {{ sub.mother_occupation }}
                {% if sub.other_features %}| Notes: {{ sub.other_features }}{% endif %}
              </span>
            </div>
          {% endfor %}
        {% else %}
          <p class="small">No student profiles saved yet. Submit the form to save and evaluate a profile.</p>
        {% endif %}
      </div>
    </div>

    <!-- Bottom: Scholarship Results -->
    <div class="card">
      <h2>Scholarship Matches {% if profile_submitted %}for {{ form.student_name }}{% endif %}</h2>
      <div class="filter-bar">
        <button class="filter-btn active" onclick="filterCards('all', this)">All ({{ scholarships|length }})</button>
        <button class="filter-btn" onclick="filterCards('eligible', this)">Eligible Now</button>
        <input id="searchBox" type="text" placeholder="Search scholarship name or provider..." onkeyup="searchCards()" style="max-width: 280px; margin-left: auto;" />
      </div>

      <div id="scholarshipList">
        {% for sch in scholarships %}
          <div class="sch-card" data-eligible="{{ 'yes' if sch.eligible else 'no' }}" data-text="{{ (sch.name ~ ' ' ~ sch.provider ~ ' ' ~ sch.description)|lower }}">
            <div class="sch-top">
              <div>
                <h3 style="margin:0; font-size:1.08rem;">{{ sch.name }}</h3>
                <div class="meta">{{ sch.provider }} • Award: <strong>{{ sch.amount }}</strong> • Deadline: {{ sch.deadline }}</div>
              </div>
              <div>
                {% if sch.eligible %}
                  <span class="badge badge-ok">Eligible ({{ sch.match_score }}% match)</span>
                {% else %}
                  <span class="badge badge-partial">Partial / Check Criteria ({{ sch.match_score }}% match)</span>
                {% endif %}
              </div>
            </div>
            <p style="margin:8px 0; font-size:0.93rem;">{{ sch.description }}</p>
            <div class="small">
              Criteria: 10th ≥ {{ sch.min_10th }}%, 12th ≥ {{ sch.min_12th }}%, Max Income ≤ ₹{{ "{:,.0f}".format(sch.max_income) }},
              Communities: {{ sch.communities|join(", ") }}, Courses: {{ sch.courses|join(", ") }}
            </div>
            {% if sch.reasons %}
              <ul class="compact">
                {% for r in sch.reasons %}
                  <li>{{ r }}</li>
                {% endfor %}
                {% for g in sch.gaps %}
                  <li style="color:#991b1b;">{{ g }}</li>
                {% endfor %}
              </ul>
            {% endif %}
          </div>
        {% endfor %}
      </div>
    </div>
  </div>

  <script>
    let currentFilter = 'all';
    function filterCards(mode, btn) {
      currentFilter = mode;
      document.querySelectorAll('.filter-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      applyFilters();
    }
    function searchCards() {
      applyFilters();
    }
    function applyFilters() {
      const q = (document.getElementById('searchBox').value || '').toLowerCase().trim();
      document.querySelectorAll('.sch-card').forEach(card => {
        const isEligible = card.dataset.eligible === 'yes';
        const text = card.dataset.text || '';
        const filterOk = currentFilter === 'all' || (currentFilter === 'eligible' && isEligible);
        const searchOk = !q || text.includes(q);
        card.style.display = (filterOk && searchOk) ? '' : 'none';
      });
    }
  </script>
</body>
</html>
"""


@app.route("/", methods=["GET", "POST"])
def index():
  
    submissions = load_submissions()
    profile_submitted = False

    if request.method == "POST":
        form_data = {
            "student_name": request.form.get("student_name", "").strip(),
            "mark_10th": request.form.get("mark_10th", "0").strip(),
            "mark_12th": request.form.get("mark_12th", "0").strip(),
            "community": request.form.get("community", "General").strip(),
            "annual_income": request.form.get("annual_income", "0").strip(),
            "father_occupation": request.form.get("father_occupation", "").strip(),
            "mother_occupation": request.form.get("mother_occupation", "").strip(),
            "department": request.form.get("department", "").strip(),
            "college_name": request.form.get("college_name", "").strip(),
            "course": request.form.get("course", "").strip(),
            "other_features": request.form.get("other_features", "").strip(),
            "submitted_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        save_submission(form_data)
        submissions = load_submissions()
        evaluated = evaluate_scholarships(form_data)
        profile_submitted = True
        return render_template_string(
            HTML_TEMPLATE,
            form=form_data,
            scholarships=evaluated,
            submissions=submissions,
            profile_submitted=profile_submitted,
        )

    # Default view before submitting a student profile
    default_scholarships = [
        {**s, "eligible": False, "match_score": 0, "reasons": [], "gaps": []}
        for s in SCHOLARSHIPS
    ]
    return render_template_string(
        HTML_TEMPLATE,
        form={},
        scholarships=default_scholarships,
        submissions=submissions,
        profile_submitted=False,
    )


@app.route("/api/scholarships", methods=["GET"])
def api_scholarships():
    return jsonify(SCHOLARSHIPS)


@app.route("/api/submissions", methods=["GET"])
def api_submissions():
    return jsonify(load_submissions())


if __name__ == "__main__":
    app.run(debug=True, port=5000)
    