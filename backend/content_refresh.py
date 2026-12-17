"""One-time, non-destructive recruiter content refresh and offline defaults.

The revision row is committed in the same transaction as the content updates.
No contact, analytics, blog, settings, or other unrelated data is removed.
Subsequent admin edits remain authoritative after the revision is applied.
"""
from pathlib import Path
import json

CONTENT = json.loads((Path(__file__).parent / 'static' / 'portfolio-content.json').read_text(encoding='utf-8'))
PROJECT_ALIASES = {
    'SuperStore Sales Dashboard & Forecast': ['SuperStore Sales Dashboard & Forecasting'],
    'Customer Churn Prediction': ['Customer Churn Prediction Dashboard'],
    'Trader Behavior Insights': ['Trader Behavior Insights Analysis'],
    'Diabetes Risk Predictor': ['Diabetes Risk Predictor (Live Web App)'],
}
CERT_ALIASES = {
    'Artificial Intelligence: Concepts & Techniques': ['Artificial Intelligence: Concepts and Techniques'],
    'Python 101 for Data Science': ['Python for Data Science'],
    'Advanced Excel, PowerPoint & Word': ['Advanced Excel'],
}
SKILL_ALIASES = {'SQL': ['SQL (PostgreSQL)'], 'Scikit-learn': ['Scikit-Learn'], 'Excel': ['Advanced Excel', 'Excel (Advanced)'], 'Jupyter': ['Jupyter / Colab'], 'GitHub Actions': [], 'Matplotlib': ['Matplotlib / Seaborn']}


def upsert(model, field, values, aliases=()):
    from extensions import db
    key = values[field]
    column = getattr(model, field)
    row = model.query.filter(column.in_([key, *aliases])).order_by(model.id).first()
    if row is None:
        row = model(**values)
        db.session.add(row)
    else:
        for k, v in values.items():
            # Preserve an existing, genuine verification URL; the refresh does
            # not contain certificate IDs or unverified issuer links.
            if k in ('credential_url', 'image_url') and not v:
                continue
            setattr(row, k, v)
    return row


def refresh_content():
    from extensions import db
    from models import ContentRevision, Project, Skill, Education, Certification, Experience, Testimonial, SiteProfile

    revision = CONTENT['revision']
    if db.session.get(ContentRevision, revision):
        return False

    # Record this revision atomically; concurrent workers cannot commit it twice.
    db.session.add(ContentRevision(revision=revision))
    db.session.flush()
    for p in CONTENT['projects']:
        upsert(Project, 'title', p, PROJECT_ALIASES.get(p['title'], []))
    for category, skills in CONTENT['skills'].items():
        for order, s in enumerate(skills, 1):
            values = dict(s, category=category, display_order=order)
            upsert(Skill, 'name', values, SKILL_ALIASES.get(s['name'], []))
    for e in CONTENT['education']:
        upsert(Education, 'degree', e)
    for c in CONTENT['certifications']:
        upsert(Certification, 'title', c, CERT_ALIASES.get(c['title'], []))
    for e in CONTENT['experience']:
        row = Experience.query.filter_by(company=e['company'], role=e['role']).first()
        if row:
            for k, v in e.items():
                setattr(row, k, v)
        else:
            db.session.add(Experience(**e))
    profile = SiteProfile.query.first()
    if not profile:
        profile = SiteProfile()
        db.session.add(profile)
    for k, v in CONTENT['profile'].items():
        setattr(profile, k, v)

    # The original seed included illustrative endorsements, not verified
    # statements from identified reviewers. Unpublish only exact seed matches.
    sample_quotes = {
        'Faculty Mentor': 'Gaurav has a sharp eye for turning messy data into a clear business story. His SuperStore dashboard surfaced margin issues we had completely missed.',
        'Project Collaborator': 'Working with Gaurav on the churn project, his structured approach to feature analysis and clear dashboarding made the risk segmentation immediately actionable.',
        'Peer Reviewer': 'What stands out about Gaurav is how he pairs solid statistical thinking with genuinely usable dashboards — not just charts, but decisions people can act on.',
    }
    for name, quote in sample_quotes.items():
        for row in Testimonial.query.filter_by(author_name=name, quote=quote).all():
            row.approved = False
    db.session.commit()
    return True
