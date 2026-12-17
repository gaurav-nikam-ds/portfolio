"""Regression checks for the one-time content update."""
from content_refresh import CONTENT, refresh_content
from extensions import db
from models import Project, Experience, Certification, SiteProfile, ContentRevision


def test_updated_public_content(client, app):
    projects = client.get('/api/projects').get_json()
    assert len(projects) >= 11
    assert len({p['github_url'] for p in projects if p.get('github_url')}) >= 11
    assert any(e['company'] == 'VELOOP Rewards' for e in client.get('/api/experience').get_json())
    assert len(client.get('/api/certifications').get_json()) >= 17
    assert 'MCA graduate' in client.get('/api/profile').get_json()['bio']
    assert client.get('/api/resume').status_code == 200


def test_refresh_does_not_reset_later_admin_edit(app):
    assert db.session.get(ContentRevision, CONTENT['revision'])
    profile = SiteProfile.query.first()
    profile.tagline = 'Owner edited headline'
    db.session.commit()
    assert refresh_content() is False
    assert SiteProfile.query.first().tagline == 'Owner edited headline'
    assert Project.query.filter_by(title='VELOOP Data Readiness Blueprint').count() == 1
