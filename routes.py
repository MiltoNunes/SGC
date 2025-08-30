from flask import render_template, request, redirect, url_for, flash
from datetime import date, datetime
from app import app, db
from models import (
    Member, ProgressiveClass, ClassProgress, SpecialtyCategory, 
    Specialty, SpecialtyProgress, SpiritualActivity, Ceremony, CeremonyCandidate
)

@app.route('/')
def dashboard():
    """Main dashboard"""
    # Get statistics
    total_members = Member.query.filter_by(member_type='pathfinder', active=True).count()
    total_leaders = Member.query.filter_by(member_type='leader', active=True).count()
    total_classes_in_progress = ClassProgress.query.filter_by(status='started').count()
    total_specialties_in_progress = SpecialtyProgress.query.filter_by(status='started').count()
    upcoming_ceremonies = Ceremony.query.filter(
        Ceremony.date >= date.today(),
        Ceremony.status == 'planned'
    ).order_by(Ceremony.date).limit(5).all()
    
    return render_template('dashboard.html', 
                         total_members=total_members,
                         total_leaders=total_leaders,
                         total_classes_in_progress=total_classes_in_progress,
                         total_specialties_in_progress=total_specialties_in_progress,
                         upcoming_ceremonies=upcoming_ceremonies)

# Member routes
@app.route('/members')
def members_list():
    """List all members"""
    member_type = request.args.get('type', 'all')
    search = request.args.get('search', '')
    
    query = Member.query
    
    if member_type != 'all':
        query = query.filter_by(member_type=member_type)
    
    if search:
        query = query.filter(Member.name.contains(search))
    
    members = query.filter_by(active=True).order_by(Member.name).all()
    
    return render_template('members/list.html', members=members, 
                         current_type=member_type, search=search)

@app.route('/members/new')
def member_new():
    """New member form"""
    return render_template('members/form.html', member=None)

@app.route('/members/<int:id>')
def member_detail(id):
    """Member detail/edit form"""
    member = Member.query.get_or_404(id)
    return render_template('members/form.html', member=member)

@app.route('/members/save', methods=['POST'])
def member_save():
    """Save member (create or update)"""
    member_id = request.form.get('id')
    
    if member_id:
        member = Member.query.get_or_404(member_id)
    else:
        member = Member()
        db.session.add(member)
    
    member.name = request.form['name']
    member.birth_date = datetime.strptime(request.form['birth_date'], '%Y-%m-%d').date()
    member.gender = request.form['gender']
    member.address = request.form['address']
    member.phone = request.form['phone']
    member.email = request.form['email']
    member.parent_name = request.form['parent_name']
    member.parent_phone = request.form['parent_phone']
    member.member_type = request.form['member_type']
    
    if not member_id:
        member.registration_date = date.today()
    
    try:
        db.session.commit()
        flash(f'Membro {member.name} salvo com sucesso!', 'success')
        return redirect(url_for('members_list'))
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao salvar membro: {str(e)}', 'error')
        return redirect(url_for('member_new' if not member_id else 'member_detail', id=member_id))

# Progressive Classes routes
@app.route('/classes')
def classes_list():
    """List progressive classes"""
    classes = ProgressiveClass.query.filter_by(active=True).order_by(ProgressiveClass.order).all()
    return render_template('classes/list.html', classes=classes)

@app.route('/classes/<int:class_id>/members')
def class_members(class_id):
    """List members in a specific class"""
    progressive_class = ProgressiveClass.query.get_or_404(class_id)
    progress_records = ClassProgress.query.filter_by(class_id=class_id).join(Member).filter_by(active=True).all()
    return render_template('classes/form.html', progressive_class=progressive_class, progress_records=progress_records)

@app.route('/classes/<int:class_id>/add_member', methods=['POST'])
def add_member_to_class():
    """Add member to progressive class"""
    class_id = request.form['class_id']
    member_id = request.form['member_id']
    
    # Check if member is already in this class
    existing = ClassProgress.query.filter_by(member_id=member_id, class_id=class_id).first()
    if existing:
        flash('Membro já está inscrito nesta classe!', 'warning')
    else:
        progress = ClassProgress(member_id=member_id, class_id=class_id)
        db.session.add(progress)
        db.session.commit()
        flash('Membro adicionado à classe com sucesso!', 'success')
    
    return redirect(url_for('class_members', class_id=class_id))

# Specialties routes
@app.route('/specialties')
def specialties_list():
    """List specialties by category"""
    categories = SpecialtyCategory.query.filter_by(active=True).all()
    return render_template('specialties/list.html', categories=categories)

@app.route('/specialties/<int:specialty_id>/members')
def specialty_members(specialty_id):
    """List members working on a specific specialty"""
    specialty = Specialty.query.get_or_404(specialty_id)
    progress_records = SpecialtyProgress.query.filter_by(specialty_id=specialty_id).join(Member).filter_by(active=True).all()
    return render_template('specialties/form.html', specialty=specialty, progress_records=progress_records)

# Spiritual activities routes
@app.route('/spiritual/bible_year')
def bible_year():
    """Bible Year tracking"""
    activities = SpiritualActivity.query.filter_by(activity_type='bible_year').join(Member).filter_by(active=True).all()
    return render_template('spiritual/bible_year.html', activities=activities)

@app.route('/spiritual/contests')
def contests():
    """Contests tracking"""
    activities = SpiritualActivity.query.filter_by(activity_type='contest').join(Member).filter_by(active=True).all()
    return render_template('spiritual/contests.html', activities=activities)

# Ceremonies routes
@app.route('/ceremonies')
def ceremonies_list():
    """List ceremonies"""
    ceremonies = Ceremony.query.order_by(Ceremony.date.desc()).all()
    return render_template('ceremonies/investiture.html', ceremonies=ceremonies)

@app.route('/ceremonies/<int:ceremony_id>/candidates')
def ceremony_candidates(ceremony_id):
    """List ceremony candidates"""
    ceremony = Ceremony.query.get_or_404(ceremony_id)
    return render_template('ceremonies/investiture.html', ceremony=ceremony)

# Reports routes
@app.route('/reports/members')
def reports_members():
    """Members report"""
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    return render_template('reports/members.html', members=members)

# Initialize data
@app.route('/initialize_data')
def initialize_data():
    """Initialize basic data for the system"""
    try:
        # Create progressive classes
        classes = [
            {'name': 'Amigo', 'name_english': 'Friend', 'order': 1, 'age_min': 6, 'age_max': 9},
            {'name': 'Companheiro', 'name_english': 'Companion', 'order': 2, 'age_min': 10, 'age_max': 11},
            {'name': 'Pesquisador', 'name_english': 'Explorer', 'order': 3, 'age_min': 12, 'age_max': 13},
            {'name': 'Excursionista', 'name_english': 'Ranger', 'order': 4, 'age_min': 14, 'age_max': 15},
            {'name': 'Pioneiro', 'name_english': 'Pioneer', 'order': 5, 'age_min': 16, 'age_max': 17},
            {'name': 'Guia', 'name_english': 'Guide', 'order': 6, 'age_min': 16, 'age_max': 99}
        ]
        
        for class_data in classes:
            if not ProgressiveClass.query.filter_by(name=class_data['name']).first():
                new_class = ProgressiveClass(**class_data)
                db.session.add(new_class)
        
        # Create specialty categories
        categories = [
            {'name': 'ADRA', 'abbreviation': 'ADRA', 'color': '#FF0000'},
            {'name': 'Artes e Habilidades Manuais', 'abbreviation': 'AHM', 'color': '#FF6600'},
            {'name': 'Atividades Agrícolas e Afins', 'abbreviation': 'AAA', 'color': '#FFFF00'},
            {'name': 'Atividades Missionárias e Comunitárias', 'abbreviation': 'AMC', 'color': '#00FF00'},
            {'name': 'Atividades Profissionais', 'abbreviation': 'AP', 'color': '#0066FF'},
            {'name': 'Atividades Recreativas', 'abbreviation': 'AR', 'color': '#6600FF'},
            {'name': 'Ciência e Saúde', 'abbreviation': 'CS', 'color': '#FF00FF'},
            {'name': 'Estudo da Natureza', 'abbreviation': 'EN', 'color': '#00FFFF'},
            {'name': 'Habilidades Domésticas', 'abbreviation': 'HD', 'color': '#996633'},
            {'name': 'Mestrados', 'abbreviation': 'ME', 'color': '#000000'}
        ]
        
        for cat_data in categories:
            if not SpecialtyCategory.query.filter_by(name=cat_data['name']).first():
                new_category = SpecialtyCategory(**cat_data)
                db.session.add(new_category)
        
        db.session.commit()
        flash('Dados iniciais criados com sucesso!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao inicializar dados: {str(e)}', 'error')
    
    return redirect(url_for('dashboard'))
