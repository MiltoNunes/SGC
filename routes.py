from flask import render_template, request, redirect, url_for, flash
from datetime import date, datetime
from app import app, db
from models import (
    Member, ProgressiveClass, ClassProgress, SpecialtyCategory, 
    Specialty, SpecialtyProgress, SpiritualActivity, Ceremony, CeremonyCandidate,
    CeremonyProgram,
    FinancialCategory, Transaction, SystemConfig,
    Unit, UnitMember, UnitMemberPerformance, ClubInfo,
    User, UserPermission, BibleReadingPlan, MemberBibleProgress
)
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import func, extract
from decimal import Decimal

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
    # Specify onclause explicitly to avoid AmbiguousForeignKeysError
    progress_records = ClassProgress.query.filter_by(class_id=class_id)\
        .join(Member, ClassProgress.member_id == Member.id)\
        .filter(Member.active == True).all()
    # Get all members for selection
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    # Get all leaders for instructor selection
    instructors = Member.query.filter(Member.member_type.in_(['leader', 'instructor']), Member.active==True).order_by(Member.name).all()
    
    return render_template('classes/form.html', 
                         progressive_class=progressive_class, 
                         progress_records=progress_records,
                         members=members,
                         instructors=instructors)

@app.route('/classes/<int:class_id>/add_member', methods=['POST'])
def add_member_to_class(class_id):
    """Add member to progressive class"""
    member_id = request.form['member_id']
    
    # Check if member is already in this class
    existing = ClassProgress.query.filter_by(member_id=member_id, class_id=class_id).first()
    if existing:
        flash('Membro já está inscrito nesta classe!', 'warning')
    else:
        progress = ClassProgress(
            member_id=member_id, 
            class_id=class_id,
            status='started',
            start_date=date.today()
        )
        db.session.add(progress)
        try:
            db.session.commit()
            flash('Membro adicionado à classe com sucesso!', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao adicionar: {str(e)}', 'error')
    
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
    # Specify onclause explicitly to avoid AmbiguousForeignKeysError
    progress_records = SpecialtyProgress.query.filter_by(specialty_id=specialty_id)\
        .join(Member, SpecialtyProgress.member_id == Member.id)\
        .filter(Member.active == True).all()
    # Get all members for selection
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    # Get all leaders for instructor selection
    instructors = Member.query.filter(Member.member_type.in_(['leader', 'instructor']), Member.active==True).order_by(Member.name).all()
    
    return render_template('specialties/form.html', 
                         specialty=specialty, 
                         progress_records=progress_records,
                         members=members,
                         instructors=instructors)

@app.route('/specialties/progress/save', methods=['POST'])
def specialty_progress_save():
    """Add or update specialty progress"""
    specialty_id = request.form['specialty_id']
    member_id = request.form['member_id']
    status = request.form.get('status', 'started')
    instructor_id = request.form.get('instructor_id')
    
    progress = SpecialtyProgress.query.filter_by(
        member_id=member_id, 
        specialty_id=specialty_id
    ).first()
    
    if not progress:
        progress = SpecialtyProgress(
            member_id=member_id,
            specialty_id=specialty_id,
            status=status,
            start_date=date.today()
        )
        db.session.add(progress)
    else:
        progress.status = status
        
    if status == 'completed' and not progress.completion_date:
        progress.completion_date = date.today()
    elif status == 'started':
        progress.completion_date = None
        
    if instructor_id:
        progress.instructor_id = instructor_id
        
    try:
        db.session.commit()
        flash('Progresso de especialidade atualizado!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao salvar: {str(e)}', 'error')
        
    return redirect(url_for('specialty_members', specialty_id=specialty_id))

@app.route('/specialties/manage/<int:category_id>')
def specialty_members_manage(category_id):
    """List specialties in a category to manage members"""
    category = SpecialtyCategory.query.get_or_404(category_id)
    specialties = Specialty.query.filter_by(category_id=category_id, active=True).all()
    return render_template('specialties/category_manage.html', category=category, specialties=specialties)

@app.route('/specialties/new', methods=['GET', 'POST'])
def specialty_new():
    """Create a new specialty"""
    if request.method == 'POST':
        name = request.form['name']
        category_id = request.form['category_id']
        requirements = request.form['requirements']
        difficulty = request.form['difficulty_level']
        
        new_s = Specialty(
            name=name,
            category_id=category_id,
            requirements=requirements,
            difficulty_level=int(difficulty)
        )
        db.session.add(new_s)
        try:
            db.session.commit()
            flash(f'Especialidade {name} cadastrada com sucesso!', 'success')
            return redirect(url_for('specialty_members_manage', category_id=category_id))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao cadastrar: {str(e)}', 'error')
            
    categories = SpecialtyCategory.query.filter_by(active=True).all()
    return render_template('specialties/specialty_form.html', categories=categories)
@app.route('/spiritual/bible_year')
def bible_year():
    """Bible Year tracking dashboard"""
    # Get overall stats
    total_pathfinders = Member.query.filter_by(member_type='pathfinder', active=True).count()
    today = date.today()
    
    # Get all members for selection
    all_members = Member.query.filter_by(active=True).order_by(Member.name).all()
    
    # Get current reading
    current_reading = BibleReadingPlan.query.filter_by(reading_date=today).first()
    
    # Get completion stats for today
    today_completions = 0
    if current_reading:
        today_completions = MemberBibleProgress.query.filter_by(
            reading_id=current_reading.id, 
            completed=True
        ).count()
    
    # Get latest progress from members
    members_progress = db.session.query(
        Member, 
        func.count(MemberBibleProgress.id).label('completed_days')
    ).join(MemberBibleProgress, Member.id == MemberBibleProgress.member_id)\
     .filter(Member.active == True, MemberBibleProgress.completed == True)\
     .group_by(Member.id).all()
    
    return render_template('spiritual/bible_year.html', 
                         current_reading=current_reading,
                         today_completions=today_completions,
                         total_pathfinders=total_pathfinders,
                         members_progress=members_progress,
                         members_list_all=all_members,
                         today=today)

@app.route('/spiritual/bible_year/plan')
def bible_year_plan():
    """Bible Year Reading Plan View"""
    plan = BibleReadingPlan.query.order_by(BibleReadingPlan.reading_date).all()
    return render_template('spiritual/bible_year_plan.html', plan=plan)

@app.route('/spiritual/bible_year/mark_completed', methods=['POST'])
def bible_mark_completed():
    """Mark a reading as completed for a member"""
    member_id = request.form.get('member_id')
    reading_id = request.form.get('reading_id')
    
    if not member_id or not reading_id:
        flash('Dados invalidos', 'error')
        return redirect(url_for('bible_year'))
        
    progress = MemberBibleProgress.query.filter_by(
        member_id=member_id, 
        reading_id=reading_id
    ).first()
    
    if not progress:
        progress = MemberBibleProgress(
            member_id=member_id,
            reading_id=reading_id,
            completed=True,
            completed_date=datetime.utcnow()
        )
        db.session.add(progress)
    else:
        progress.completed = True
        progress.completed_date = datetime.utcnow()
        
    try:
        db.session.commit()
        flash('Leitura registrada com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao registrar leitura: {str(e)}', 'error')
        
    return redirect(url_for('bible_year'))

@app.route('/spiritual/bible_year/initialize_plan')
def initialize_bible_plan():
    """Initialize a sample bible reading plan for the year"""
    try:
        # Sample data for initial plan
        today = date.today()
        # Just a few days for demonstration
        sample_readings = [
            (today, "Genesis 1-3"),
            (date(today.year, today.month, today.day + 1 if today.day < 28 else today.day), "Genesis 4-6"),
            # Add more or use a full dataset in a real production environment
        ]
        
        for r_date, r_text in sample_readings:
            if not BibleReadingPlan.query.filter_by(reading_date=r_date).first():
                new_r = BibleReadingPlan(reading_date=r_date, books_chapters=r_text)
                db.session.add(new_r)
        
        db.session.commit()
        flash('Plano de leitura inicializado!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao inicializar plano: {str(e)}', 'error')
        
    return redirect(url_for('bible_year'))

@app.route('/spiritual/contests')
def contests():
    """Contests tracking"""
    activities = SpiritualActivity.query.filter_by(activity_type='contest').join(Member).filter_by(active=True).all()
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    return render_template('spiritual/contests.html', activities=activities, members=members)

@app.route('/spiritual/contests/add', methods=['POST'])
def contest_add():
    """Add a member to a contest"""
    member_id = request.form['member_id']
    activity_name = request.form['activity_name']
    
    # Check if already participating
    existing = SpiritualActivity.query.filter_by(
        member_id=member_id, 
        activity_type='contest',
        activity_name=activity_name
    ).first()
    
    if existing:
        flash('Membro já está participando deste concurso!', 'warning')
    else:
        new_activity = SpiritualActivity(
            member_id=member_id,
            activity_type='contest',
            activity_name=activity_name,
            status='active',
            start_date=date.today()
        )
        db.session.add(new_activity)
        db.session.commit()
        flash('Participante adicionado com sucesso!', 'success')
        
    return redirect(url_for('contests'))

@app.route('/spiritual/contests/add_points/<int:id>', methods=['POST'])
def contest_add_points(id):
    """Add points to a contest activity"""
    activity = SpiritualActivity.query.get_or_404(id)
    points = int(request.form.get('points', 0))
    activity.progress += points
    db.session.commit()
    flash(f'{points} pontos adicionados!', 'success')
    return redirect(url_for('contests'))

@app.route('/spiritual/contests/faca-a-soma', methods=['GET', 'POST'])
def faca_a_soma():
    """Interactive 'Faça a Soma' contest"""
    if request.method == 'POST':
        member_id = request.form.get('member_id')
        unit_id = request.form.get('unit_id')
        answer = request.form.get('answer')
        correct_answer = request.form.get('correct_answer')
        
        member = Member.query.get(member_id)
        is_correct = int(answer) == int(correct_answer)
        
        if is_correct:
            # Add points to member's contest activity
            # Use ASCII-safe name for activity to avoid encoding issues with some DB drivers
            activity_name = 'Faca a Soma'
            activity = SpiritualActivity.query.filter_by(
                member_id=member_id, 
                activity_type='contest', 
                activity_name=activity_name
            ).first()
            
            if not activity:
                # Create the activity if it doesn't exist
                activity = SpiritualActivity(
                    member_id=member_id,
                    activity_type='contest',
                    activity_name=activity_name,
                    progress=0,
                    status='active',
                    start_date=date.today()
                )
                db.session.add(activity)
                db.session.flush() # Ensure ID is generated
            
            activity.progress = (activity.progress or 0) + 10
            
            # Add performance score to unit
            perf = UnitMemberPerformance(
                unit_id=unit_id,
                member_id=member_id,
                evaluation_date=date.today(),
                memorization_score=10,
                notes="Acertou o 'Faça a Soma'"
            )
            db.session.add(perf)
            try:
                db.session.commit()
                flash(f'Parabéns {member.name}! Resposta correta. 10 pontos para sua unidade.', 'success')
            except Exception as e:
                db.session.rollback()
                app.logger.error(f"Erro ao salvar progresso: {str(e)}")
                flash('Erro ao salvar sua pontuação.', 'error')
        else:
            flash('Resposta incorreta. Continue estudando a Bíblia!', 'warning')
            
        return redirect(url_for('faca_a_soma'))

    # Questions database (could be moved to a separate file/db table)
    questions = [
        {
            'id': 1,
            'left_img': '/static/img/batismo.jpg',
            'left_text': 'Idade do batismo de Jesus',
            'left_val': 30,
            'right_img': '/static/img/apocalipse.jpg',
            'right_text': 'Número de capítulos do Apocalipse',
            'right_val': 22,
            'sum': 52
        },
        {
            'id': 2,
            'left_img': 'https://upload.wikimedia.org/wikipedia/commons/thumb/7/7d/The_Creation_of_Adam_San_Pietro_in_Vincoli.jpg/300px-The_Creation_of_Adam_San_Pietro_in_Vincoli.jpg',
            'left_text': 'Dias da criação',
            'left_val': 6,
            'right_img': 'https://upload.wikimedia.org/wikipedia/commons/thumb/a/a4/Ten_Commandments_at_Museum_of_the_Great_Synagogue.jpg/300px-Ten_Commandments_at_Museum_of_the_Great_Synagogue.jpg',
            'right_text': 'Os Dez Mandamentos',
            'right_val': 10,
            'sum': 16
        }
    ]
    import random
    question = random.choice(questions)
    
    units = Unit.query.filter_by(active=True).all()
    members = Member.query.filter_by(active=True, member_type='pathfinder').all()
    
    return render_template('spiritual/faca_a_soma.html', 
                         question=question, 
                         units=units, 
                         members=members)

# Ceremonies routes
@app.route('/ceremonies')
def ceremonies_list():
    """List ceremonies"""
    ceremonies = Ceremony.query.order_by(Ceremony.date.desc()).all()
    return render_template('ceremonies/investiture.html', ceremonies=ceremonies)

@app.route('/ceremonies/new', methods=['GET', 'POST'])
def ceremony_new():
    """Create a new ceremony"""
    if request.method == 'POST':
        name = request.form['name']
        ceremony_type = request.form['ceremony_type']
        ceremony_date = datetime.strptime(request.form['date'], '%Y-%m-%d').date()
        location = request.form['location']
        description = request.form['description']
        
        new_c = Ceremony(
            name=name,
            ceremony_type=ceremony_type,
            date=ceremony_date,
            location=location,
            description=description,
            status='planned'
        )
        db.session.add(new_c)
        try:
            db.session.commit()
            flash(f'Cerimônia {name} agendada com sucesso!', 'success')
            return redirect(url_for('ceremonies_list'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao agendar: {str(e)}', 'error')
            
    return render_template('ceremonies/ceremony_form.html', ceremony=None)

@app.route('/ceremonies/<int:ceremony_id>/edit', methods=['GET', 'POST'])
def ceremony_edit(ceremony_id):
    """Edit an existing ceremony"""
    ceremony = Ceremony.query.get_or_404(ceremony_id)
    if request.method == 'POST':
        ceremony.name = request.form['name']
        ceremony.ceremony_type = request.form['ceremony_type']
        ceremony.date = datetime.strptime(request.form['date'], '%Y-%m-%d').date()
        ceremony.location = request.form['location']
        ceremony.description = request.form['description']
        ceremony.status = request.form['status']
        
        try:
            db.session.commit()
            flash(f'Cerimônia {ceremony.name} atualizada!', 'success')
            return redirect(url_for('ceremonies_list'))
        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao atualizar: {str(e)}', 'error')
            
    return render_template('ceremonies/ceremony_form.html', ceremony=ceremony)

@app.route('/ceremonies/<int:ceremony_id>/candidates')
def ceremony_candidates(ceremony_id):
    """List and manage candidates for a ceremony"""
    ceremony = Ceremony.query.get_or_404(ceremony_id)
    candidates = CeremonyCandidate.query.filter_by(ceremony_id=ceremony_id).all()
    # Get all members for selection
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    
    return render_template('ceremonies/candidates.html', 
                         ceremony=ceremony, 
                         candidates=candidates,
                         members=members)

@app.route('/ceremonies/candidates/add', methods=['POST'])
def ceremony_candidate_add():
    """Add a candidate to a ceremony"""
    try:
        ceremony_id = request.form['ceremony_id']
        member_id = request.form['member_id']
        candidate_type = request.form['candidate_type']
        item_name = request.form.get('item_name', '')
        
        candidate = CeremonyCandidate(
            ceremony_id=ceremony_id,
            member_id=member_id,
            candidate_type=candidate_type,
            item_name=item_name
        )
        db.session.add(candidate)
        db.session.commit()
        flash('Candidato adicionado com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        # Use a safe way to format error message without encoding issues
        flash('Erro ao adicionar candidato: dados invalidos.', 'error')
        app.logger.error(f"Error adding candidate: {str(e)}")
        
    return redirect(url_for('ceremony_candidates', ceremony_id=request.form.get('ceremony_id')))

@app.route('/ceremonies/candidates/approve/<int:id>', methods=['POST'])
def ceremony_candidate_approve(id):
    """Approve a candidate for investiture"""
    candidate = CeremonyCandidate.query.get_or_404(id)
    candidate.approved = True
    db.session.commit()
    flash('Candidato aprovado!', 'success')
    return redirect(url_for('ceremony_candidates', ceremony_id=candidate.ceremony_id))

@app.route('/ceremonies/<int:ceremony_id>/program')
def ceremony_program(ceremony_id):
    """Manage ceremony program items"""
    ceremony = Ceremony.query.get_or_404(ceremony_id)
    program_items = CeremonyProgram.query.filter_by(ceremony_id=ceremony_id).order_by(CeremonyProgram.item_order).all()
    return render_template('ceremonies/program.html', ceremony=ceremony, program_items=program_items)

@app.route('/ceremonies/program/add', methods=['POST'])
def ceremony_program_add():
    """Add item to ceremony program"""
    ceremony_id = request.form['ceremony_id']
    item_name = request.form['item_name']
    responsible_name = request.form['responsible_name']
    item_order = request.form.get('item_order', 0)
    
    new_item = CeremonyProgram(
        ceremony_id=ceremony_id,
        item_name=item_name,
        responsible_name=responsible_name,
        item_order=item_order
    )
    db.session.add(new_item)
    try:
        db.session.commit()
        flash('Item adicionado ao programa!', 'success')
    except Exception as e:
        db.session.rollback()
        # Log the actual error for debugging
        app.logger.error(f"Erro ao adicionar item ao programa: {str(e)}")
        flash('Erro ao adicionar item ao programa.', 'error')
    
    return redirect(url_for('ceremony_program', ceremony_id=ceremony_id))

@app.route('/ceremonies/program/delete/<int:id>', methods=['POST'])
def ceremony_program_delete(id):
    """Delete item from ceremony program"""
    item = CeremonyProgram.query.get_or_404(id)
    ceremony_id = item.ceremony_id
    db.session.delete(item)
    db.session.commit()
    flash('Item removido do programa.', 'success')
    return redirect(url_for('ceremony_program', ceremony_id=ceremony_id))

@app.route('/ceremonies/<int:ceremony_id>/report')
def ceremony_report(ceremony_id):
    """Generate ceremony report (printable view)"""
    ceremony = Ceremony.query.get_or_404(ceremony_id)
    candidates = CeremonyCandidate.query.filter_by(ceremony_id=ceremony_id).all()
    program_items = CeremonyProgram.query.filter_by(ceremony_id=ceremony_id).order_by(CeremonyProgram.item_order).all()
    return render_template('ceremonies/report.html', 
                         ceremony=ceremony, 
                         candidates=candidates, 
                         program_items=program_items)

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
            {'name': 'Amigo', 'name_english': 'Friend', 'order': 1, 'age_min': 10, 'age_max': 10, 'color': '#0000FF'},
            {'name': 'Companheiro', 'name_english': 'Companion', 'order': 2, 'age_min': 11, 'age_max': 11, 'color': '#FF0000'},
            {'name': 'Pesquisador', 'name_english': 'Explorer', 'order': 3, 'age_min': 12, 'age_max': 12, 'color': '#008000'},
            {'name': 'Pioneiro', 'name_english': 'Pioneer', 'order': 4, 'age_min': 13, 'age_max': 13, 'color': '#808080'},
            {'name': 'Excursionista', 'name_english': 'Ranger', 'order': 5, 'age_min': 14, 'age_max': 14, 'color': '#800080'},
            {'name': 'Guia', 'name_english': 'Guide', 'order': 6, 'age_min': 15, 'age_max': 15, 'color': '#FFFF00'}
        ]
        
        for class_data in classes:
            existing_class = ProgressiveClass.query.filter_by(name=class_data['name']).first()
            if not existing_class:
                new_class = ProgressiveClass(**class_data)
                db.session.add(new_class)
            else:
                existing_class.color = class_data['color']
                existing_class.order = class_data['order']
                existing_class.age_min = class_data['age_min']
                existing_class.age_max = class_data['age_max']
        
        db.session.commit()
        # Explicitly update all classes in the DB to ensure they have the right colors
        for class_data in classes:
            db.session.execute(
                db.update(ProgressiveClass)
                .where(ProgressiveClass.name == class_data['name'])
                .values(color=class_data['color'])
            )
        db.session.commit()
        flash('Dados iniciais e cores atualizados com sucesso!', 'success')
        
        # Create specialty categories
        categories = [
            {'name': 'ADRA', 'abbreviation': 'ADRA', 'color': '#FF0000'},
            {'name': 'Artes e Habilidades Manuais', 'abbreviation': 'AHM', 'color': '#FF6600'},
            {'name': 'Atividades Agricolas e Afins', 'abbreviation': 'AAA', 'color': '#FFFF00'},
            {'name': 'Atividades Missionarias e Comunitarias', 'abbreviation': 'AMC', 'color': '#00FF00'},
            {'name': 'Atividades Profissionais', 'abbreviation': 'AP', 'color': '#0066FF'},
            {'name': 'Atividades Recreativas', 'abbreviation': 'AR', 'color': '#6600FF'},
            {'name': 'Ciencia e Saude', 'abbreviation': 'CS', 'color': '#FF00FF'},
            {'name': 'Estudo da Natureza', 'abbreviation': 'EN', 'color': '#00FFFF'},
            {'name': 'Habilidades Domesticas', 'abbreviation': 'HD', 'color': '#996633'},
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
        # Use a safe way to format error message without encoding issues
        flash(f'Erro ao inicializar dados: {str(e)}', 'error')
    
    return redirect(url_for('dashboard'))

# Financial routes
@app.route('/finance')
def finance_dashboard():
    """Financial dashboard"""
    # Get current month statistics
    current_month = date.today().month
    current_year = date.today().year
    
    # Total income and expenses for current month
    monthly_income = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.transaction_type == 'income',
        extract('month', Transaction.transaction_date) == current_month,
        extract('year', Transaction.transaction_date) == current_year
    ).scalar() or Decimal('0.00')
    
    monthly_expenses = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.transaction_type == 'expense',
        extract('month', Transaction.transaction_date) == current_month,
        extract('year', Transaction.transaction_date) == current_year
    ).scalar() or Decimal('0.00')
    
    # Total balance
    total_income = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.transaction_type == 'income'
    ).scalar() or Decimal('0.00')
    
    total_expenses = db.session.query(func.sum(Transaction.amount)).filter(
        Transaction.transaction_type == 'expense'
    ).scalar() or Decimal('0.00')
    
    balance = total_income - total_expenses
    
    # Recent transactions
    recent_transactions = Transaction.query.order_by(Transaction.transaction_date.desc()).limit(10).all()
    
    # Income and expense categories
    income_categories = FinancialCategory.query.filter_by(category_type='income', active=True).all()
    expense_categories = FinancialCategory.query.filter_by(category_type='expense', active=True).all()
    
    return render_template('finance/dashboard.html',
                         monthly_income=monthly_income,
                         monthly_expenses=monthly_expenses,
                         total_income=total_income,
                         total_expenses=total_expenses,
                         balance=balance,
                         recent_transactions=recent_transactions,
                         income_categories=income_categories,
                         expense_categories=expense_categories)

@app.route('/finance/transactions')
def transactions_list():
    """List all transactions"""
    transaction_type = request.args.get('type', 'all')
    category_id = request.args.get('category_id', '')
    search = request.args.get('search', '')
    
    query = Transaction.query
    
    if transaction_type != 'all':
        query = query.filter_by(transaction_type=transaction_type)
    
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    if search:
        query = query.filter(Transaction.description.contains(search))
    
    transactions = query.order_by(Transaction.transaction_date.desc()).all()
    categories = FinancialCategory.query.filter_by(active=True).all()
    
    return render_template('finance/transactions.html',
                         transactions=transactions,
                         categories=categories,
                         current_type=transaction_type,
                         current_category=category_id,
                         search=search)

@app.route('/finance/transaction/new')
def transaction_new():
    """New transaction form"""
    categories = FinancialCategory.query.filter_by(active=True).all()
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    return render_template('finance/transaction_form.html', 
                         transaction=None, 
                         categories=categories,
                         members=members)

@app.route('/finance/transaction/<int:id>')
def transaction_detail(id):
    """Transaction detail/edit form"""
    transaction = Transaction.query.get_or_404(id)
    categories = FinancialCategory.query.filter_by(active=True).all()
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    return render_template('finance/transaction_form.html', 
                         transaction=transaction,
                         categories=categories,
                         members=members)

@app.route('/finance/transaction/save', methods=['POST'])
def transaction_save():
    """Save transaction (create or update)"""
    transaction_id = request.form.get('id')
    
    if transaction_id:
        transaction = Transaction.query.get_or_404(transaction_id)
    else:
        transaction = Transaction()
        db.session.add(transaction)
    
    transaction.description = request.form['description']
    transaction.amount = Decimal(request.form['amount'])
    transaction.transaction_type = request.form['transaction_type']
    transaction.category_id = request.form['category_id']
    transaction.transaction_date = datetime.strptime(request.form['transaction_date'], '%Y-%m-%d').date()
    transaction.payment_method = request.form['payment_method']
    transaction.reference_number = request.form['reference_number']
    transaction.member_id = request.form['member_id'] if request.form['member_id'] else None
    transaction.notes = request.form['notes']
    
    if not transaction_id:
        # For new transactions, set created_by (in a real system, this would be the logged-in user)
        transaction.created_by = 1  # Assuming first member is admin
    
    try:
        db.session.commit()
        flash(f'Transação "{transaction.description}" salva com sucesso!', 'success')
        return redirect(url_for('transactions_list'))
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao salvar transação: {str(e)}', 'error')
        return redirect(url_for('transaction_new' if not transaction_id else 'transaction_detail', id=transaction_id))

@app.route('/finance/categories')
def financial_categories():
    """List financial categories"""
    categories = FinancialCategory.query.filter_by(active=True).order_by(FinancialCategory.name).all()
    return render_template('finance/categories.html', categories=categories)

@app.route('/finance/reports')
def financial_reports():
    """Financial reports"""
    # Monthly income/expense report
    current_year = date.today().year
    monthly_data = []
    
    for month in range(1, 13):
        month_income = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.transaction_type == 'income',
            extract('month', Transaction.transaction_date) == month,
            extract('year', Transaction.transaction_date) == current_year
        ).scalar() or Decimal('0.00')
        
        month_expenses = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.transaction_type == 'expense',
            extract('month', Transaction.transaction_date) == month,
            extract('year', Transaction.transaction_date) == current_year
        ).scalar() or Decimal('0.00')
        
        monthly_data.append({
            'month': month,
            'month_name': date(current_year, month, 1).strftime('%B'),
            'income': month_income,
            'expenses': month_expenses,
            'balance': month_income - month_expenses
        })
    
    # Category breakdown
    category_breakdown = []
    for category in FinancialCategory.query.filter_by(active=True).all():
        total = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.category_id == category.id
        ).scalar() or Decimal('0.00')
        
        if total > 0:
            category_breakdown.append({
                'category': category,
                'total': total
            })
    
    return render_template('finance/reports.html',
                         monthly_data=monthly_data,
                         category_breakdown=category_breakdown,
                         current_year=current_year)

# Configuration routes
@app.route('/config')
def system_config():
    """System configuration"""
    configs = SystemConfig.query.order_by(SystemConfig.category, SystemConfig.config_key).all()
    config_categories = db.session.query(SystemConfig.category).distinct().all()
    return render_template('config/settings.html', 
                         configs=configs,
                         config_categories=[cat[0] for cat in config_categories])

@app.route('/config/save', methods=['POST'])
def config_save():
    """Save system configuration"""
    for key, value in request.form.items():
        if key.startswith('config_'):
            config_key = key.replace('config_', '')
            config = SystemConfig.query.filter_by(config_key=config_key).first()
            
            if config:
                config.config_value = value
                config.updated_at = datetime.utcnow()
            else:
                config = SystemConfig(
                    config_key=config_key,
                    config_value=value,
                    category='general'
                )
                db.session.add(config)
    
    try:
        db.session.commit()
        flash('Configurações salvas com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao salvar configurações: {str(e)}', 'error')
    
    return redirect(url_for('system_config'))

# Initialize financial data
@app.route('/initialize_financial_data')
def initialize_financial_data():
    """Initialize basic financial categories"""
    try:
        # Income categories
        income_categories = [
            {'name': 'Dizimos', 'category_type': 'income', 'description': 'Dizimos dos membros', 'color': '#28a745'},
            {'name': 'Ofertas', 'category_type': 'income', 'description': 'Ofertas especiais', 'color': '#17a2b8'},
            {'name': 'Doacoes', 'category_type': 'income', 'description': 'Doacoes de terceiros', 'color': '#20c997'},
            {'name': 'Eventos', 'category_type': 'income', 'description': 'Renda de eventos e atividades', 'color': '#fd7e14'},
        ]
        
        # Expense categories
        expense_categories = [
            {'name': 'Material Didatico', 'category_type': 'expense', 'description': 'Livros, apostilas, materiais', 'color': '#dc3545'},
            {'name': 'Equipamentos', 'category_type': 'expense', 'description': 'Uniformes, distintivos, equipamentos', 'color': '#e83e8c'},
            {'name': 'Transporte', 'category_type': 'expense', 'description': 'Onibus, combustivel para acampamentos', 'color': '#6f42c1'},
            {'name': 'Alimentacao', 'category_type': 'expense', 'description': 'Lanches, refeicoes em eventos', 'color': '#fd7e14'},
            {'name': 'Manutencao', 'category_type': 'expense', 'description': 'Reparos e manutencao geral', 'color': '#6c757d'},
        ]
        
        all_categories = income_categories + expense_categories
        
        for cat_data in all_categories:
            if not FinancialCategory.query.filter_by(name=cat_data['name']).first():
                new_category = FinancialCategory(**cat_data)
                db.session.add(new_category)
        
        # Initialize basic system configurations
        basic_configs = [
            {'config_key': 'club_name', 'config_value': 'Clube de Desbravadores', 'description': 'Nome do clube', 'category': 'club'},
            {'config_key': 'club_address', 'config_value': '', 'description': 'Endereco do clube', 'category': 'club'},
            {'config_key': 'club_phone', 'config_value': '', 'description': 'Telefone do clube', 'category': 'club'},
            {'config_key': 'club_email', 'config_value': '', 'description': 'Email do clube', 'category': 'club'},
            {'config_key': 'financial_year_start', 'config_value': '01', 'description': 'Mes de inicio do ano financeiro', 'category': 'finance'},
            {'config_key': 'currency_symbol', 'config_value': 'R$', 'description': 'Simbolo da moeda', 'category': 'finance'},
        ]
        
        for config_data in basic_configs:
            if not SystemConfig.query.filter_by(config_key=config_data['config_key']).first():
                new_config = SystemConfig(**config_data)
                db.session.add(new_config)
        
        db.session.commit()
        flash('Dados financeiros e configurações inicializados com sucesso!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao inicializar dados financeiros: {str(e)}', 'error')
    
    return redirect(url_for('finance_dashboard'))

# Balancete route
@app.route('/finance/balancete')
def finance_balancete():
    """Financial balance sheet (Balancete)"""
    current_year = date.today().year
    current_month = date.today().month
    
    # Monthly data for balancete
    monthly_data = []
    accumulated_balance = Decimal('0.00')
    
    for month in range(1, current_month + 1):
        month_income = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.transaction_type == 'income',
            extract('month', Transaction.transaction_date) == month,
            extract('year', Transaction.transaction_date) == current_year
        ).scalar() or Decimal('0.00')
        
        month_expenses = db.session.query(func.sum(Transaction.amount)).filter(
            Transaction.transaction_type == 'expense',
            extract('month', Transaction.transaction_date) == month,
            extract('year', Transaction.transaction_date) == current_year
        ).scalar() or Decimal('0.00')
        
        month_balance = month_income - month_expenses
        accumulated_balance += month_balance
        
        monthly_data.append({
            'month': month,
            'month_name': date(current_year, month, 1).strftime('%B'),
            'income': month_income,
            'expenses': month_expenses,
            'balance': month_balance,
            'accumulated': accumulated_balance
        })
    
    # Get category totals
    income_by_category = db.session.query(
        FinancialCategory.name,
        FinancialCategory.color,
        func.sum(Transaction.amount).label('total')
    ).join(Transaction).filter(
        Transaction.transaction_type == 'income',
        extract('year', Transaction.transaction_date) == current_year
    ).group_by(FinancialCategory.id).all()
    
    expense_by_category = db.session.query(
        FinancialCategory.name,
        FinancialCategory.color,
        func.sum(Transaction.amount).label('total')
    ).join(Transaction).filter(
        Transaction.transaction_type == 'expense',
        extract('year', Transaction.transaction_date) == current_year
    ).group_by(FinancialCategory.id).all()
    
    return render_template('finance/balancete.html',
                         monthly_data=monthly_data,
                         income_by_category=income_by_category,
                         expense_by_category=expense_by_category,
                         current_year=current_year,
                         accumulated_balance=accumulated_balance)

@app.route('/finance/estado_contas')
def finance_estado_contas():
    """Account statement (Estado de Contas)"""
    # Get all transactions ordered by date
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    query = Transaction.query.order_by(Transaction.transaction_date.asc())
    
    if start_date:
        query = query.filter(Transaction.transaction_date >= datetime.strptime(start_date, '%Y-%m-%d').date())
    if end_date:
        query = query.filter(Transaction.transaction_date <= datetime.strptime(end_date, '%Y-%m-%d').date())
    
    transactions = query.all()
    
    # Calculate running balance
    running_balance = Decimal('0.00')
    transaction_data = []
    
    for trans in transactions:
        if trans.transaction_type == 'income':
            running_balance += trans.amount
        else:
            running_balance -= trans.amount
        
        transaction_data.append({
            'transaction': trans,
            'running_balance': running_balance
        })
    
    return render_template('finance/estado_contas.html',
                         transaction_data=transaction_data,
                         final_balance=running_balance,
                         start_date=start_date,
                         end_date=end_date)

# Secretaria routes
@app.route('/secretaria')
def secretaria_dashboard():
    """Secretary dashboard"""
    total_members = Member.query.filter_by(active=True).count()
    total_pathfinders = Member.query.filter_by(member_type='pathfinder', active=True).count()
    total_leaders = Member.query.filter_by(member_type='leader', active=True).count()
    total_units = Unit.query.filter_by(active=True).count()
    
    # Recent registrations
    recent_members = Member.query.filter_by(active=True).order_by(Member.created_at.desc()).limit(5).all()
    
    # Units overview
    units = Unit.query.filter_by(active=True).all()
    
    return render_template('secretaria/dashboard.html',
                         total_members=total_members,
                         total_pathfinders=total_pathfinders,
                         total_leaders=total_leaders,
                         total_units=total_units,
                         recent_members=recent_members,
                         units=units)

@app.route('/secretaria/clube')
def club_info():
    """Club information"""
    club = ClubInfo.query.first()
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    return render_template('secretaria/club_info.html', club=club, members=members)

@app.route('/secretaria/clube/save', methods=['POST'])
def club_info_save():
    """Save club information"""
    club = ClubInfo.query.first()
    if not club:
        club = ClubInfo()
        db.session.add(club)
    
    club.name = request.form['name']
    club.region = request.form['region']
    club.district = request.form['district']
    club.church = request.form['church']
    club.address = request.form['address']
    club.phone = request.form['phone']
    club.email = request.form['email']
    club.foundation_date = datetime.strptime(request.form['foundation_date'], '%Y-%m-%d').date() if request.form['foundation_date'] else None
    club.director_id = request.form['director_id'] if request.form['director_id'] else None
    club.vice_director_id = request.form['vice_director_id'] if request.form['vice_director_id'] else None
    club.secretary_id = request.form['secretary_id'] if request.form['secretary_id'] else None
    club.treasurer_id = request.form['treasurer_id'] if request.form['treasurer_id'] else None
    
    try:
        db.session.commit()
        flash('Informacoes do clube salvas com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao salvar informacoes do clube: {str(e)}', 'error')
    
    return redirect(url_for('club_info'))

# Unidades routes
@app.route('/secretaria/unidades')
def units_list():
    """List all units"""
    units = Unit.query.filter_by(active=True).order_by(Unit.name).all()
    return render_template('secretaria/units_list.html', units=units)

@app.route('/secretaria/unidades/nova')
def unit_new():
    """New unit form"""
    leaders = Member.query.filter(Member.member_type.in_(['leader', 'instructor']), Member.active==True).order_by(Member.name).all()
    return render_template('secretaria/unit_form.html', unit=None, leaders=leaders)

@app.route('/secretaria/unidades/<int:id>')
def unit_detail(id):
    """Unit detail/edit form"""
    unit = Unit.query.get_or_404(id)
    leaders = Member.query.filter(Member.member_type.in_(['leader', 'instructor']), Member.active==True).order_by(Member.name).all()
    pathfinders = Member.query.filter_by(member_type='pathfinder', active=True).order_by(Member.name).all()
    unit_members = UnitMember.query.filter_by(unit_id=id, active=True).all()
    return render_template('secretaria/unit_form.html', unit=unit, leaders=leaders, pathfinders=pathfinders, unit_members=unit_members)

@app.route('/secretaria/unidades/save', methods=['POST'])
def unit_save():
    """Save unit"""
    unit_id = request.form.get('id')
    
    if unit_id:
        unit = Unit.query.get_or_404(unit_id)
    else:
        unit = Unit()
        db.session.add(unit)
    
    unit.name = request.form['name']
    unit.motto = request.form['motto']
    unit.color = request.form['color']
    unit.description = request.form['description']
    unit.leader_id = request.form['leader_id'] if request.form['leader_id'] else None
    unit.counselor_id = request.form['counselor_id'] if request.form['counselor_id'] else None
    
    try:
        db.session.commit()
        flash(f'Unidade "{unit.name}" salva com sucesso!', 'success')
        return redirect(url_for('unit_detail', id=unit.id))
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao salvar unidade: {str(e)}', 'error')
        return redirect(url_for('units_list'))

@app.route('/secretaria/unidades/<int:unit_id>/adicionar_membro', methods=['POST'])
def unit_add_member(unit_id):
    """Add member to unit"""
    member_id = request.form['member_id']
    role = request.form.get('role', 'member')
    
    # Check if member is already in unit
    existing = UnitMember.query.filter_by(unit_id=unit_id, member_id=member_id, active=True).first()
    if existing:
        flash('Este membro ja esta na unidade!', 'warning')
        return redirect(url_for('unit_detail', id=unit_id))
    
    unit_member = UnitMember(
        unit_id=unit_id,
        member_id=member_id,
        role=role
    )
    db.session.add(unit_member)
    
    try:
        db.session.commit()
        flash('Membro adicionado a unidade com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao adicionar membro: {str(e)}', 'error')
    
    return redirect(url_for('unit_detail', id=unit_id))

# Cantinho da Unidade routes
@app.route('/secretaria/cantinho/<int:unit_id>')
def unit_corner(unit_id):
    """Unit corner - overview of unit performance"""
    unit = Unit.query.get_or_404(unit_id)
    unit_members = UnitMember.query.filter_by(unit_id=unit_id, active=True).all()
    
    # Get latest performance for each member
    member_performance = []
    for um in unit_members:
        latest_perf = UnitMemberPerformance.query.filter_by(
            unit_id=unit_id, 
            member_id=um.member_id
        ).order_by(UnitMemberPerformance.evaluation_date.desc()).first()
        
        member_performance.append({
            'member': um.member,
            'role': um.role,
            'performance': latest_perf
        })
    
    return render_template('secretaria/unit_corner.html',
                         unit=unit,
                         member_performance=member_performance)

@app.route('/secretaria/cantinho/<int:unit_id>/avaliar/<int:member_id>')
def unit_evaluate_member(unit_id, member_id):
    """Form to evaluate a member's performance"""
    unit = Unit.query.get_or_404(unit_id)
    member = Member.query.get_or_404(member_id)
    
    # Get previous evaluations
    previous_evaluations = UnitMemberPerformance.query.filter_by(
        unit_id=unit_id,
        member_id=member_id
    ).order_by(UnitMemberPerformance.evaluation_date.desc()).limit(5).all()
    
    return render_template('secretaria/evaluate_member.html',
                         unit=unit,
                         member=member,
                         previous_evaluations=previous_evaluations)

@app.route('/secretaria/cantinho/avaliar/save', methods=['POST'])
def unit_evaluation_save():
    """Save member evaluation"""
    unit_id = request.form['unit_id']
    member_id = request.form['member_id']
    
    evaluation = UnitMemberPerformance(
        unit_id=unit_id,
        member_id=member_id,
        evaluation_date=datetime.strptime(request.form['evaluation_date'], '%Y-%m-%d').date(),
        attendance_score=int(request.form['attendance_score']),
        participation_score=int(request.form['participation_score']),
        uniform_score=int(request.form['uniform_score']),
        behavior_score=int(request.form['behavior_score']),
        memorization_score=int(request.form['memorization_score']),
        activities_completed=int(request.form['activities_completed']),
        notes=request.form['notes'],
        evaluated_by=1  # In real system, this would be the logged-in user
    )
    db.session.add(evaluation)
    
    try:
        db.session.commit()
        flash('Avaliacao registrada com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao registrar avaliacao: {str(e)}', 'error')
    
    return redirect(url_for('unit_corner', unit_id=unit_id))

# User Management Routes
@app.route('/config/usuarios')
def users_list():
    """List all system users"""
    users = User.query.order_by(User.username).all()
    return render_template('config/users_list.html', users=users)

@app.route('/config/usuarios/novo')
def user_new():
    """New user form"""
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    modules = ['membros', 'classes', 'especialidades', 'espiritual', 'cerimonias', 
               'secretaria', 'tesouraria', 'relatorios', 'configuracoes']
    return render_template('config/user_form.html', user=None, members=members, modules=modules)

@app.route('/config/usuarios/<int:id>')
def user_detail(id):
    """User detail/edit form"""
    user = User.query.get_or_404(id)
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    modules = ['membros', 'classes', 'especialidades', 'espiritual', 'cerimonias', 
               'secretaria', 'tesouraria', 'relatorios', 'configuracoes']
    return render_template('config/user_form.html', user=user, members=members, modules=modules)

@app.route('/config/usuarios/save', methods=['POST'])
def user_save():
    """Save user"""
    user_id = request.form.get('id')
    
    if user_id:
        user = User.query.get_or_404(user_id)
    else:
        user = User()
        db.session.add(user)
    
    user.username = request.form['username']
    user.email = request.form['email']
    user.full_name = request.form['full_name']
    user.role = request.form['role']
    user.member_id = request.form['member_id'] if request.form['member_id'] else None
    user.active = 'active' in request.form
    
    # Handle password
    password = request.form.get('password')
    if password:
        user.password_hash = generate_password_hash(password)
    
    try:
        db.session.commit()
        
        # Handle permissions for non-admin users
        if user.role != 'admin':
            # Clear existing permissions
            UserPermission.query.filter_by(user_id=user.id).delete()
            
            modules = ['membros', 'classes', 'especialidades', 'espiritual', 'cerimonias', 
                       'secretaria', 'tesouraria', 'relatorios', 'configuracoes']
            
            for module in modules:
                can_view = f'perm_{module}_view' in request.form
                can_create = f'perm_{module}_create' in request.form
                can_edit = f'perm_{module}_edit' in request.form
                can_delete = f'perm_{module}_delete' in request.form
                
                if can_view or can_create or can_edit or can_delete:
                    perm = UserPermission(
                        user_id=user.id,
                        module=module,
                        can_view=can_view,
                        can_create=can_create,
                        can_edit=can_edit,
                        can_delete=can_delete
                    )
                    db.session.add(perm)
            
            db.session.commit()
        
        flash(f'Usuario "{user.username}" salvo com sucesso!', 'success')
        return redirect(url_for('user_detail', id=user.id))
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao salvar usuario: {str(e)}', 'error')
        return redirect(url_for('users_list'))

@app.route('/config/usuarios/<int:id>/toggle_active', methods=['POST'])
def user_toggle_active(id):
    """Toggle user active status"""
    user = User.query.get_or_404(id)
    user.active = not user.active
    
    try:
        db.session.commit()
        status = 'ativado' if user.active else 'desativado'
        flash(f'Usuario "{user.username}" {status} com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao alterar status do usuario: {str(e)}', 'error')
    
    return redirect(url_for('users_list'))

@app.route('/config/permissoes')
def permissions_overview():
    """Overview of all permissions by module"""
    users = User.query.filter_by(active=True).order_by(User.username).all()
    modules = ['membros', 'classes', 'especialidades', 'espiritual', 'cerimonias', 
               'secretaria', 'tesouraria', 'relatorios', 'configuracoes']
    
    module_names = {
        'membros': 'Membros',
        'classes': 'Classes',
        'especialidades': 'Especialidades',
        'espiritual': 'Espiritual',
        'cerimonias': 'Cerimonias',
        'secretaria': 'Secretaria',
        'tesouraria': 'Tesouraria',
        'relatorios': 'Relatorios',
        'configuracoes': 'Configuracoes'
    }
    
    return render_template('config/permissions_overview.html', 
                         users=users, 
                         modules=modules,
                         module_names=module_names)
