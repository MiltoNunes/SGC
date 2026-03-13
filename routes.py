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
    total_members = Member.query.filter_by(member_type='pathfinder', active=True).count()
    total_leaders = Member.query.filter_by(member_type='leader', active=True).count()
    total_classes_in_progress = ClassProgress.query.filter_by(status='started').count()
    total_specialties_in_progress = SpecialtyProgress.query.filter_by(status='started').count()
    upcoming_ceremonies = Ceremony.query.filter(Ceremony.date >= date.today(), Ceremony.status == 'planned').order_by(Ceremony.date).limit(5).all()
    return render_template('dashboard.html', total_members=total_members, total_leaders=total_leaders, total_classes_in_progress=total_classes_in_progress, total_specialties_in_progress=total_specialties_in_progress, upcoming_ceremonies=upcoming_ceremonies)

@app.route('/units/cantinho')
def units_performance_hub():
    units = Unit.query.filter_by(active=True).all()
    selected_unit_id = request.args.get('unit_id', type=int)
    query = UnitMemberPerformance.query
    if selected_unit_id: query = query.filter_by(unit_id=selected_unit_id)
    performances = query.order_by(UnitMemberPerformance.evaluation_date.desc()).all()
    return render_template('units/performance_hub.html', units=units, performances=performances, selected_unit_id=selected_unit_id)

@app.route('/units/performance/save', methods=['POST'])
def units_performance_save():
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
        flash('Desempenho registrado!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro: {str(e)}', 'error')
    return redirect(url_for('units_performance_hub', unit_id=request.form.get('unit_id')))

@app.route('/api/units/<int:unit_id>/members')
def api_unit_members(unit_id):
    unit_members = UnitMember.query.filter_by(unit_id=unit_id, active=True).all()
    return [{'id': um.member.id, 'name': um.member.name} for um in unit_members]

@app.route('/members')
def members_list():
    member_type = request.args.get('type', 'all')
    search = request.args.get('search', '')
    query = Member.query
    if member_type != 'all': query = query.filter_by(member_type=member_type)
    if search: query = query.filter(Member.name.contains(search))
    members = query.filter_by(active=True).order_by(Member.name).all()
    return render_template('members/list.html', members=members, current_type=member_type, search=search)

@app.route('/members/new')
def member_new(): return render_template('members/form.html', member=None)

@app.route('/members/<int:id>')
def member_detail(id):
    member = Member.query.get_or_404(id)
    return render_template('members/form.html', member=member)

@app.route('/members/save', methods=['POST'])
def member_save():
    member_id = request.form.get('id')
    member = Member.query.get(member_id) if member_id else Member()
    if not member_id: db.session.add(member)
    member.name, member.gender, member.address, member.phone, member.email, member.parent_name, member.parent_phone, member.member_type = request.form['name'], request.form['gender'], request.form['address'], request.form['phone'], request.form['email'], request.form['parent_name'], request.form['parent_phone'], request.form['member_type']
    member.birth_date = datetime.strptime(request.form['birth_date'], '%Y-%m-%d').date()
    if not member_id: member.registration_date = date.today()
    db.session.commit()
    flash('Membro salvo!', 'success')
    return redirect(url_for('members_list'))

@app.route('/classes')
def classes_list():
    classes = ProgressiveClass.query.filter_by(active=True).order_by(ProgressiveClass.order).all()
    return render_template('classes/list.html', classes=classes)

@app.route('/classes/<int:class_id>/members')
def class_members(class_id):
    progressive_class = ProgressiveClass.query.get_or_404(class_id)
    progress_records = ClassProgress.query.filter_by(class_id=class_id).join(Member).filter(Member.active == True).all()
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    instructors = Member.query.filter(Member.member_type.in_(['leader', 'instructor']), Member.active==True).order_by(Member.name).all()
    return render_template('classes/form.html', progressive_class=progressive_class, progress_records=progress_records, members=members, instructors=instructors)

@app.route('/specialties')
def specialties_list():
    categories = SpecialtyCategory.query.filter_by(active=True).all()
    return render_template('specialties/list.html', categories=categories)

@app.route('/specialties/<int:specialty_id>/members')
def specialty_members(specialty_id):
    specialty = Specialty.query.get_or_404(specialty_id)
    progress_records = SpecialtyProgress.query.filter_by(specialty_id=specialty_id).join(Member).filter(Member.active == True).all()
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
    else: progress.status = status
    if status == 'completed' and not progress.completion_date: progress.completion_date = date.today()
    db.session.commit()
    return redirect(url_for('specialty_members', specialty_id=specialty_id))

@app.route('/spiritual/bible-year')
def bible_year():
    return render_template('spiritual/bible_year_dashboard.html')

@app.route('/spiritual/bible-year/manage')
def bible_year_manage():
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    ranking_data = db.session.query(
        Member.id,
        Member.name,
        func.count(SpiritualActivity.id).label('days')
    ).join(SpiritualActivity).filter(
        SpiritualActivity.activity_type == 'bible_year',
        SpiritualActivity.status == 'completed'
    ).group_by(Member.id, Member.name).order_by(func.count(SpiritualActivity.id).desc()).all()
    ranking = [{'name': r.name, 'days': r.days} for r in ranking_data]
    return render_template('spiritual/bible_year.html', members=members, ranking=ranking)

@app.route('/spiritual/bible-year/save', methods=['POST'])
def bible_year_save():
    try:
        member_id = request.form.get('member_id')
        reading = request.form.get('reading')
        if not member_id:
            flash('Selecione um desbravador.', 'error')
            return redirect(url_for('bible_year_manage'))
            
        # Create a record in SpiritualActivity to track progress
        new_activity = SpiritualActivity(
            member_id=int(member_id),
            activity_type='bible_year',
            activity_name='Ano Bíblico',
            start_date=date.today(),
            status='completed',
            notes=reading
        )
        db.session.add(new_activity)
        db.session.commit()
        flash('Leitura registrada com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error in bible_year_save: {str(e)}")
        flash('Erro ao registrar leitura.', 'error')
    return redirect(url_for('bible_year_manage'))

@app.route('/spiritual/contests')
def contests():
    activities = SpiritualActivity.query.filter_by(activity_type='contest').all()
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    return render_template('spiritual/contests.html', activities=activities, members=members)

@app.route('/spiritual/contest/add', methods=['POST'])
def contest_add():
    try:
        member_id = request.form.get('member_id')
        activity_name = request.form.get('activity_name')
        if not member_id:
            flash('Selecione um desbravador.', 'error')
            return redirect(url_for('contests'))
            
        new_activity = SpiritualActivity(
            member_id=int(member_id),
            activity_type='contest',
            activity_name=activity_name,
            start_date=date.today(),
            status='active',
            progress=0
        )
        db.session.add(new_activity)
        db.session.commit()
        flash('Participante adicionado!', 'success')
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error in contest_add: {str(e)}")
        flash('Erro ao adicionar participante.', 'error')
    return redirect(url_for('contests'))

@app.route('/spiritual/contest/add-points/<int:id>', methods=['POST'])
def contest_add_points(id):
    activity = SpiritualActivity.query.get_or_404(id)
    activity.progress = (activity.progress or 0) + int(request.form.get('points', 0))
    db.session.commit()
    flash('Pontos adicionados!', 'success')
    return redirect(url_for('contests'))

FACA_A_SOMA_QUESTIONS = [
    {'left_icon': 'fa-water', 'left_color': 'info',    'left_text': 'Idade de Jesus ao ser batizado',          'left_val': 30,
     'right_icon': 'fa-book', 'right_color': 'danger',  'right_text': 'Capitulos de Apocalipse',                'right_val': 22, 'sum': 52},
    {'left_icon': 'fa-cloud-rain', 'left_color': 'primary', 'left_text': 'Dias de chuva no diluvio de Noe',    'left_val': 40,
     'right_icon': 'fa-users', 'right_color': 'success', 'right_text': 'Apostolos de Jesus',                   'right_val': 12, 'sum': 52},
    {'left_icon': 'fa-scroll', 'left_color': 'warning', 'left_text': 'Livros do Antigo Testamento',            'left_val': 39,
     'right_icon': 'fa-cross', 'right_color': 'info',   'right_text': 'Livros do Novo Testamento',             'right_val': 27, 'sum': 66},
    {'left_icon': 'fa-tablet-alt', 'left_color': 'danger','left_text': 'Mandamentos de Deus',                  'left_val': 10,
     'right_icon': 'fa-star-of-david','right_color':'warning','right_text': 'Tribos de Israel',                'right_val': 12, 'sum': 22},
    {'left_icon': 'fa-moon', 'left_color': 'secondary', 'left_text': 'Dias de jejum de Jesus no deserto',      'left_val': 40,
     'right_icon': 'fa-book-open','right_color': 'success','right_text': 'Capitulos do Evangelho de Joao',     'right_val': 21, 'sum': 61},
    {'left_icon': 'fa-bible', 'left_color': 'primary',  'left_text': 'Total de livros da Biblia',              'left_val': 66,
     'right_icon': 'fa-users', 'right_color': 'warning', 'right_text': 'Apostolos de Jesus',                   'right_val': 12, 'sum': 78},
    {'left_icon': 'fa-shoe-prints','left_color': 'info', 'left_text': 'Anos de Israel no deserto',             'left_val': 40,
     'right_icon': 'fa-calendar-week','right_color':'danger','right_text': 'Dias de criacao mais descanso',    'right_val': 7,  'sum': 47},
    {'left_icon': 'fa-heart', 'left_color': 'danger',   'left_text': 'Frutos do Espirito Santo (Gl 5)',        'left_val': 9,
     'right_icon': 'fa-fire', 'right_color': 'warning',  'right_text': 'Dons do Espirito (1 Co 12)',           'right_val': 9,  'sum': 18},
    {'left_icon': 'fa-fish', 'left_color': 'info',      'left_text': 'Paes no milagre da multiplicacao',       'left_val': 5,
     'right_icon': 'fa-fish', 'right_color': 'primary',  'right_text': 'Peixes no mesmo milagre',              'right_val': 2,  'sum': 7},
    {'left_icon': 'fa-music', 'left_color': 'success',  'left_text': 'Capitulos do livro de Salmos',           'left_val': 150,
     'right_icon': 'fa-scroll','right_color': 'secondary','right_text': 'Livros do Antigo Testamento',         'right_val': 39, 'sum': 189},
]

@app.route('/spiritual/faca-a-soma')
def faca_a_soma():
    import random
    members = Member.query.filter_by(active=True).order_by(Member.name).all()
    units = Unit.query.filter_by(active=True).all()
    q = random.choice(FACA_A_SOMA_QUESTIONS)

    unit_scores_raw = db.session.query(
        Unit.id,
        Unit.name,
        func.coalesce(func.sum(UnitMemberPerformance.participation_score), 0).label('total')
    ).outerjoin(UnitMemberPerformance, Unit.id == UnitMemberPerformance.unit_id
    ).filter(Unit.active == True
    ).group_by(Unit.id, Unit.name
    ).order_by(func.coalesce(func.sum(UnitMemberPerformance.participation_score), 0).desc()
    ).all()
    unit_scores = [{'name': r.name, 'total': r.total} for r in unit_scores_raw]

    return render_template('spiritual/faca_a_soma.html', members=members, units=units, question=q, unit_scores=unit_scores)

PONTOS_POR_ACERTO = 10

@app.route('/spiritual/faca-a-soma/verify', methods=['GET', 'POST'])
def faca_a_soma_verify():
    if request.method == 'GET':
        return redirect(url_for('faca_a_soma'))
    try:
        answer = int(request.form.get('answer'))
        correct_answer = int(request.form.get('correct_answer'))
        unit_id = request.form.get('unit_id')
        member_id = request.form.get('member_id')

        if answer == correct_answer:
            unit = Unit.query.get(int(unit_id)) if unit_id else None
            perf = UnitMemberPerformance(
                unit_id=int(unit_id),
                member_id=int(member_id),
                evaluation_date=date.today(),
                participation_score=PONTOS_POR_ACERTO,
                notes="Faca a Soma - acerto"
            )
            db.session.add(perf)
            db.session.commit()
            unit_name = unit.name if unit else 'sua unidade'
            flash(f'Correto! +{PONTOS_POR_ACERTO} pontos para {unit_name}!', 'success')
        else:
            flash('Incorreto. Tente novamente!', 'error')
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error in faca_a_soma_verify: {str(e)}")
        flash('Erro na verificacao. Tente novamente.', 'error')
    return redirect(url_for('faca_a_soma'))

@app.route('/ceremonies')
def ceremonies_list():
    ceremonies = Ceremony.query.order_by(Ceremony.date.desc()).all()
    return render_template('ceremonies/investiture.html', ceremonies=ceremonies)

@app.route('/secretaria')
def secretaria_dashboard(): return render_template('secretaria/dashboard.html')

@app.route('/secretaria/club-info')
def club_info():
    info = ClubInfo.query.first()
    return render_template('secretaria/club_info.html', info=info)

@app.route('/secretaria/club-info/save', methods=['POST'])
def club_info_save():
    info = ClubInfo.query.first() or ClubInfo()
    if not info.id: db.session.add(info)
    info.name = request.form['name']
    db.session.commit()
    flash('Informações salvas!', 'success')
    return redirect(url_for('club_info'))

@app.route('/secretaria/units')
def units_list():
    units = Unit.query.all()
    return render_template('secretaria/units_list.html', units=units)

@app.route('/finance')
def finance_dashboard(): return render_template('finance/dashboard.html')

@app.route('/finance/transactions')
def transactions_list():
    transactions = Transaction.query.order_by(Transaction.transaction_date.desc()).all()
    return render_template('finance/list.html', transactions=transactions)

@app.route('/finance/categories')
def financial_categories():
    categories = FinancialCategory.query.all()
    return render_template('finance/categories.html', categories=categories)

@app.route('/finance/balancete')
def finance_balancete(): return render_template('finance/balancete.html')

@app.route('/finance/estado-contas')
def finance_estado_contas(): return render_template('finance/estado_contas.html')

@app.route('/finance/transaction/new')
def transaction_new(): return render_template('finance/form.html')

@app.route('/finance/reports')
def financial_reports(): return render_template('finance/reports.html')

@app.route('/reports/members')
def reports_members(): return render_template('reports/members.html')

@app.route('/config')
def system_config():
    configs = SystemConfig.query.all()
    return render_template('config/settings.html', configs=configs)

@app.route('/config/reset-db', methods=['POST'])
def reset_database():
    try:
        from sqlalchemy import text
        tables = [
            'unit_member_performance', 'unit_members', 'units',
            'ceremony_candidates', 'ceremony_programs', 'ceremonies',
            'spiritual_activities', 'specialty_progress', 'specialties',
            'specialty_categories', 'class_progress', 'progressive_classes',
            'transactions', 'financial_categories',
            'member_bible_progress', 'bible_reading_plans',
            'user_permissions', 'users',
            'club_info', 'system_config', 'members'
        ]
        for table in tables:
            try:
                db.session.execute(text(f'DELETE FROM {table}'))
            except Exception:
                db.session.rollback()
        db.session.commit()
        flash('Todos os dados foram apagados com sucesso.', 'success')
    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Error resetting DB: {str(e)}")
        flash('Erro ao resetar o banco de dados.', 'error')
    return redirect(url_for('system_config'))

@app.route('/config/users')
def users_list():
    users = User.query.all()
    return render_template('config/users.html', users=users)

@app.route('/config/permissions')
def permissions_overview(): return render_template('config/permissions.html')

@app.route('/config/init-finance')
def initialize_financial_data():
    flash('Dados inicializados!', 'success')
    return redirect(url_for('system_config'))
