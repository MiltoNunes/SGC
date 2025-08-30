from flask import render_template, request, redirect, url_for, flash
from datetime import date, datetime
from app import app, db
from models import (
    Member, ProgressiveClass, ClassProgress, SpecialtyCategory, 
    Specialty, SpecialtyProgress, SpiritualActivity, Ceremony, CeremonyCandidate,
    FinancialCategory, Transaction, SystemConfig
)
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
            {'name': 'Dízimos', 'category_type': 'income', 'description': 'Dízimos dos membros', 'color': '#28a745'},
            {'name': 'Ofertas', 'category_type': 'income', 'description': 'Ofertas especiais', 'color': '#17a2b8'},
            {'name': 'Doações', 'category_type': 'income', 'description': 'Doações de terceiros', 'color': '#20c997'},
            {'name': 'Eventos', 'category_type': 'income', 'description': 'Renda de eventos e atividades', 'color': '#fd7e14'},
        ]
        
        # Expense categories
        expense_categories = [
            {'name': 'Material Didático', 'category_type': 'expense', 'description': 'Livros, apostilas, materiais', 'color': '#dc3545'},
            {'name': 'Equipamentos', 'category_type': 'expense', 'description': 'Uniformes, distintivos, equipamentos', 'color': '#e83e8c'},
            {'name': 'Transporte', 'category_type': 'expense', 'description': 'Ônibus, combustível para acampamentos', 'color': '#6f42c1'},
            {'name': 'Alimentação', 'category_type': 'expense', 'description': 'Lanches, refeições em eventos', 'color': '#fd7e14'},
            {'name': 'Manutenção', 'category_type': 'expense', 'description': 'Reparos e manutenção geral', 'color': '#6c757d'},
        ]
        
        all_categories = income_categories + expense_categories
        
        for cat_data in all_categories:
            if not FinancialCategory.query.filter_by(name=cat_data['name']).first():
                new_category = FinancialCategory(**cat_data)
                db.session.add(new_category)
        
        # Initialize basic system configurations
        basic_configs = [
            {'config_key': 'club_name', 'config_value': 'Clube de Desbravadores', 'description': 'Nome do clube', 'category': 'club'},
            {'config_key': 'club_address', 'config_value': '', 'description': 'Endereço do clube', 'category': 'club'},
            {'config_key': 'club_phone', 'config_value': '', 'description': 'Telefone do clube', 'category': 'club'},
            {'config_key': 'club_email', 'config_value': '', 'description': 'Email do clube', 'category': 'club'},
            {'config_key': 'financial_year_start', 'config_value': '01', 'description': 'Mês de início do ano financeiro', 'category': 'finance'},
            {'config_key': 'currency_symbol', 'config_value': 'R$', 'description': 'Símbolo da moeda', 'category': 'finance'},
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
