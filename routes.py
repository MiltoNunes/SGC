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

@app.context_processor
def inject_now():
    return {'now': datetime.utcnow}

@app.route('/')
def dashboard():
    """Main dashboard"""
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

# Unit Performance Routes
@app.route('/units/cantinho')
def units_performance_hub():
    """Cantinho de Unidade - Performance Dashboard"""
    units = Unit.query.filter_by(active=True).all()
    selected_unit_id = request.args.get('unit_id', type=int)
    
    query = UnitMemberPerformance.query
    if selected_unit_id:
        query = query.filter_by(unit_id=selected_unit_id)
    
    performances = query.order_by(UnitMemberPerformance.evaluation_date.desc()).all()
    
    return render_template('units/performance_hub.html', 
                         units=units, 
                         performances=performances,
                         selected_unit_id=selected_unit_id)

@app.route('/units/performance/save', methods=['POST'])
def units_performance_save():
    """Save a new performance record"""
    try:
        perf = UnitMemberPerformance(
            unit_id=request.form['unit_id'],
            member_id=request.form['member_id'],
            evaluation_date=datetime.strptime(request.form['evaluation_date'], '%Y-%m-%d').date(),
            attendance_score=int(request.form.get('attendance_score', 0)),
            participation_score=int(request.form.get('participation_score', 0)),
            uniform_score=int(request.form.get('uniform_score', 0)),
            behavior_score=int(request.form.get('behavior_score', 0)),
            memorization_score=int(request.form.get('memorization_score', 0)),
            activities_completed=int(request.form.get('activities_completed', 0)),
            notes=request.form.get('notes', '')
        )
        db.session.add(perf)
        db.session.commit()
        flash('Desempenho registrado com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao registrar: {str(e)}', 'error')
    
    return redirect(url_for('units_performance_hub', unit_id=request.form.get('unit_id')))

@app.route('/api/units/<int:unit_id>/members')
def api_unit_members(unit_id):
    """API endpoint to get members of a unit"""
    unit_members = UnitMember.query.filter_by(unit_id=unit_id, active=True).all()
    return [{'id': um.member.id, 'name': um.member.name} for um in unit_members]

# Member Routes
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
    return render_template('members/list.html', members=members, current_type=member_type, search=search)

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

# Class Routes
@app.route('/classes')
def classes_list():
    """List progressive classes"""
    classes = ProgressiveClass.query.filter_by(active=True).order_by(ProgressiveClass.order).all()
    return render_template('classes/list.html', classes=classes)

@app.route('/classes/<int:class_id>/members')
def class_members(class_id):
    """List members in a specific class"""
    progressive_class = ProgressiveClass.query.get_or_404(class_id)
    progress_records = ClassProgress.query.filter_by(class_id=class_id).join(Member, ClassProgress.member_id == Member.id).filter(Member.active == True).all()
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    instructors = Member.query.filter(Member.member_type.in_(['leader', 'instructor']), Member.active==True).order_by(Member.name).all()
    return render_template('classes/form.html', progressive_class=progressive_class, progress_records=progress_records, members=members, instructors=instructors)

# Specialty Routes
@app.route('/specialties')
def specialties_list():
    categories = SpecialtyCategory.query.filter_by(active=True).all()
    return render_template('specialties/list.html', categories=categories)

@app.route('/specialties/<int:specialty_id>/members')
def specialty_members(specialty_id):
    specialty = Specialty.query.get_or_404(specialty_id)
    progress_records = SpecialtyProgress.query.filter_by(specialty_id=specialty_id).join(Member, SpecialtyProgress.member_id == Member.id).filter(Member.active == True).all()
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    instructors = Member.query.filter(Member.member_type.in_(['leader', 'instructor']), Member.active==True).order_by(Member.name).all()
    return render_template('specialties/form.html', specialty=specialty, progress_records=progress_records, members=members, instructors=instructors)

@app.route('/specialties/progress/save', methods=['POST'])
def specialty_progress_save():
    specialty_id = request.form['specialty_id']
    member_id = request.form['member_id']
    status = request.form.get('status', 'started')
    progress = SpecialtyProgress.query.filter_by(member_id=member_id, specialty_id=specialty_id).first()
    if not progress:
        progress = SpecialtyProgress(member_id=member_id, specialty_id=specialty_id, status=status, start_date=date.today())
        db.session.add(progress)
    else:
        progress.status = status
    if status == 'completed' and not progress.completion_date:
        progress.completion_date = date.today()
    db.session.commit()
    return redirect(url_for('specialty_members', specialty_id=specialty_id))

# Spiritual Activities Routes
@app.route('/spiritual/bible-year')
def bible_year():
    return render_template('spiritual/activities.html')

@app.route('/spiritual/contests')
def contests():
    activities = SpiritualActivity.query.filter_by(activity_type='contest').all()
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    return render_template('spiritual/contests.html', activities=activities, members=members)

@app.route('/spiritual/contest/add', methods=['POST'])
def contest_add():
    try:
        member_id = request.form['member_id']
        activity_name = request.form['activity_name']
        activity = SpiritualActivity(
            member_id=member_id,
            activity_type='contest',
            activity_name=activity_name,
            start_date=date.today(),
            status='active',
            progress=0
        )
        db.session.add(activity)
        db.session.commit()
        flash('Participante adicionado com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao adicionar: {str(e)}', 'error')
    return redirect(url_for('contests'))

@app.route('/spiritual/contest/add-points/<int:id>', methods=['POST'])
def contest_add_points(id):
    try:
        activity = SpiritualActivity.query.get_or_404(id)
        points = int(request.form.get('points', 0))
        activity.progress = (activity.progress or 0) + points
        db.session.commit()
        flash(f'{points} pontos adicionados!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao adicionar pontos: {str(e)}', 'error')
    return redirect(url_for('contests'))

@app.route('/spiritual/faca-a-soma')
def faca_a_soma():
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    units = Unit.query.filter_by(active=True).all()
    q = {
        'left_img': '/static/img/batismo.jpg', 
        'left_text': 'Número de Adventistas no mundo (Milhões)', 
        'right_img': '/static/img/apocalipse.jpg', 
        'right_text': 'Número de Capítulos de Apocalipse', 
        'sum': 44
    }
    return render_template('spiritual/faca_a_soma.html', members=members, units=units, question=q)

@app.route('/spiritual/faca-a-soma/verify', methods=['POST'])
def faca_a_soma_verify():
    try:
        member_id = request.form.get('member_id')
        unit_id = request.form.get('unit_id')
        answer = request.form.get('answer')
        correct_answer = request.form.get('correct_answer')
        if int(answer) == int(correct_answer):
            perf = UnitMemberPerformance(unit_id=unit_id, member_id=member_id, evaluation_date=date.today(), memorization_score=10, notes="Acertou o Faca a Soma")
            db.session.add(perf)
            db.session.commit()
            flash('Parabéns! Resposta correta.', 'success')
        else:
            flash('Resposta incorreta.', 'error')
    except Exception:
        db.session.rollback()
    return redirect(url_for('faca_a_soma'))

# Ceremony Routes
@app.route('/ceremonies')
def ceremonies_list():
    ceremonies = Ceremony.query.order_by(Ceremony.date.desc()).all()
    return render_template('ceremonies/list.html', ceremonies=ceremonies)

# Secretaria Routes
@app.route('/secretaria')
def secretaria_dashboard():
    return render_template('secretaria/dashboard.html')

@app.route('/secretaria/club-info')
def club_info():
    info = ClubInfo.query.first()
    return render_template('secretaria/club_info.html', info=info)

@app.route('/secretaria/units')
def units_list():
    units = Unit.query.all()
    return render_template('secretaria/units.html', units=units)

# Finance Routes
@app.route('/finance')
def finance_dashboard():
    return render_template('finance/dashboard.html')

@app.route('/finance/transactions')
def transactions_list():
    transactions = Transaction.query.order_by(Transaction.transaction_date.desc()).all()
    return render_template('finance/list.html', transactions=transactions)

@app.route('/finance/categories')
def financial_categories():
    categories = FinancialCategory.query.all()
    return render_template('finance/categories.html', categories=categories)

@app.route('/finance/balancete')
def finance_balancete():
    return render_template('finance/balancete.html')

@app.route('/finance/estado-contas')
def finance_estado_contas():
    return render_template('finance/estado_contas.html')

@app.route('/finance/transaction/new')
def transaction_new():
    return render_template('finance/form.html')

@app.route('/finance/reports')
def financial_reports():
    return render_template('finance/reports.html')

# Report Routes
@app.route('/reports/members')
def reports_members():
    return render_template('reports/members.html')

# System Config Routes
@app.route('/config')
def system_config():
    configs = SystemConfig.query.all()
    return render_template('config/list.html', configs=configs)

@app.route('/config/users')
def users_list():
    users = User.query.all()
    return render_template('config/users.html', users=users)

@app.route('/config/permissions')
def permissions_overview():
    return render_template('config/permissions.html')

@app.route('/config/init-finance')
def initialize_financial_data():
    flash('Dados inicializados!', 'success')
    return redirect(url_for('system_config'))
