from datetime import datetime, date
from app import db
from sqlalchemy import String, Text, Date, DateTime, Boolean, Integer, ForeignKey
from sqlalchemy.orm import relationship

class Member(db.Model):
    """Model for club members (Pathfinders and leaders)"""
    __tablename__ = 'members'
    
    id = db.Column(Integer, primary_key=True)
    name = db.Column(String(100), nullable=False)
    birth_date = db.Column(Date, nullable=False)
    gender = db.Column(String(10), nullable=False)
    address = db.Column(Text)
    phone = db.Column(String(20))
    email = db.Column(String(100))
    parent_name = db.Column(String(100))
    parent_phone = db.Column(String(20))
    member_type = db.Column(String(20), nullable=False)  # 'pathfinder', 'leader', 'instructor'
    active = db.Column(Boolean, default=True)
    registration_date = db.Column(Date, default=date.today)
    created_at = db.Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    class_progress = relationship("ClassProgress", back_populates="member", cascade="all, delete-orphan", foreign_keys="ClassProgress.member_id")
    specialty_progress = relationship("SpecialtyProgress", back_populates="member", cascade="all, delete-orphan", foreign_keys="SpecialtyProgress.member_id")
    spiritual_activities = relationship("SpiritualActivity", back_populates="member", cascade="all, delete-orphan")
    ceremony_candidates = relationship("CeremonyCandidate", back_populates="member", cascade="all, delete-orphan")

class ProgressiveClass(db.Model):
    """Model for progressive classes (Friend, Companion, etc.)"""
    __tablename__ = 'progressive_classes'
    
    id = db.Column(Integer, primary_key=True)
    name = db.Column(String(50), nullable=False, unique=True)
    name_english = db.Column(String(50), nullable=False)
    order = db.Column(Integer, nullable=False)  # Order of progression
    age_min = db.Column(Integer)
    age_max = db.Column(Integer)
    description = db.Column(Text)
    requirements = db.Column(Text)
    color = db.Column(String(7))  # Hex color code
    active = db.Column(Boolean, default=True)
    
    # Relationships
    class_progress = relationship("ClassProgress", back_populates="progressive_class")

class ClassProgress(db.Model):
    """Model for member's progress in progressive classes"""
    __tablename__ = 'class_progress'
    
    id = db.Column(Integer, primary_key=True)
    member_id = db.Column(Integer, ForeignKey('members.id'), nullable=False)
    class_id = db.Column(Integer, ForeignKey('progressive_classes.id'), nullable=False)
    status = db.Column(String(20), default='started')  # 'started', 'completed', 'invested'
    start_date = db.Column(Date, default=date.today)
    completion_date = db.Column(Date)
    investiture_date = db.Column(Date)
    instructor_id = db.Column(Integer, ForeignKey('members.id'))
    notes = db.Column(Text)
    
    # Relationships
    member = relationship("Member", back_populates="class_progress", foreign_keys=[member_id])
    progressive_class = relationship("ProgressiveClass", back_populates="class_progress")
    instructor = relationship("Member", foreign_keys=[instructor_id])

class SpecialtyCategory(db.Model):
    """Model for specialty categories"""
    __tablename__ = 'specialty_categories'
    
    id = db.Column(Integer, primary_key=True)
    name = db.Column(String(100), nullable=False, unique=True)
    abbreviation = db.Column(String(10))
    description = db.Column(Text)
    color = db.Column(String(7))  # Hex color code
    active = db.Column(Boolean, default=True)
    
    # Relationships
    specialties = relationship("Specialty", back_populates="category")

class Specialty(db.Model):
    """Model for specialty badges"""
    __tablename__ = 'specialties'
    
    id = db.Column(Integer, primary_key=True)
    name = db.Column(String(100), nullable=False)
    category_id = db.Column(Integer, ForeignKey('specialty_categories.id'), nullable=False)
    requirements = db.Column(Text)
    difficulty_level = db.Column(Integer, default=1)  # 1-3
    active = db.Column(Boolean, default=True)
    
    # Relationships
    category = relationship("SpecialtyCategory", back_populates="specialties")
    specialty_progress = relationship("SpecialtyProgress", back_populates="specialty")

class SpecialtyProgress(db.Model):
    """Model for member's progress in specialties"""
    __tablename__ = 'specialty_progress'
    
    id = db.Column(Integer, primary_key=True)
    member_id = db.Column(Integer, ForeignKey('members.id'), nullable=False)
    specialty_id = db.Column(Integer, ForeignKey('specialties.id'), nullable=False)
    status = db.Column(String(20), default='started')  # 'started', 'completed'
    start_date = db.Column(Date, default=date.today)
    completion_date = db.Column(Date)
    instructor_id = db.Column(Integer, ForeignKey('members.id'))
    notes = db.Column(Text)
    
    # Relationships
    member = relationship("Member", back_populates="specialty_progress", foreign_keys=[member_id])
    specialty = relationship("Specialty", back_populates="specialty_progress")
    instructor = relationship("Member", foreign_keys=[instructor_id])

class SpiritualActivity(db.Model):
    """Model for spiritual activities tracking"""
    __tablename__ = 'spiritual_activities'
    
    id = db.Column(Integer, primary_key=True)
    member_id = db.Column(Integer, ForeignKey('members.id'), nullable=False)
    activity_type = db.Column(String(50), nullable=False)  # 'bible_year', 'spirit_prophecy', 'contest', 'study'
    activity_name = db.Column(String(100), nullable=False)
    progress = db.Column(Integer, default=0)  # Percentage or points
    status = db.Column(String(20), default='active')  # 'active', 'completed', 'paused'
    start_date = db.Column(Date, default=date.today)
    completion_date = db.Column(Date)
    notes = db.Column(Text)
    
    # Relationships
    member = relationship("Member", back_populates="spiritual_activities")

class Ceremony(db.Model):
    """Model for ceremonies (investiture, club opening, etc.)"""
    __tablename__ = 'ceremonies'
    
    id = db.Column(Integer, primary_key=True)
    name = db.Column(String(100), nullable=False)
    ceremony_type = db.Column(String(50), nullable=False)  # 'investiture', 'club_opening', 'admission'
    date = db.Column(Date, nullable=False)
    location = db.Column(String(200))
    description = db.Column(Text)
    status = db.Column(String(20), default='planned')  # 'planned', 'completed', 'cancelled'
    
    # Relationships
    candidates = relationship("CeremonyCandidate", back_populates="ceremony")
    program_items = relationship("CeremonyProgram", back_populates="ceremony", cascade="all, delete-orphan")

class CeremonyProgram(db.Model):
    """Model for ceremony program items (hymn, prayer, meditation, etc.)"""
    __tablename__ = 'ceremony_programs'
    
    id = db.Column(Integer, primary_key=True)
    ceremony_id = db.Column(Integer, ForeignKey('ceremonies.id'), nullable=False)
    item_order = db.Column(Integer, default=0)
    item_name = db.Column(String(100), nullable=False)  # Ex: "Hino Inicial", "Meditacao"
    responsible_name = db.Column(String(100))  # Person responsible for the item
    notes = db.Column(Text)
    
    # Relationships
    ceremony = relationship("Ceremony", back_populates="program_items")

class CeremonyCandidate(db.Model):
    """Model for ceremony candidates"""
    __tablename__ = 'ceremony_candidates'
    
    id = db.Column(Integer, primary_key=True)
    ceremony_id = db.Column(Integer, ForeignKey('ceremonies.id'), nullable=False)
    member_id = db.Column(Integer, ForeignKey('members.id'), nullable=False)
    candidate_type = db.Column(String(50), nullable=False)  # 'class', 'specialty', 'admission'
    item_name = db.Column(String(100))  # Class or specialty name
    approved = db.Column(Boolean, default=False)
    notes = db.Column(Text)
    
    # Relationships
    ceremony = relationship("Ceremony", back_populates="candidates")
    member = relationship("Member", back_populates="ceremony_candidates")

class FinancialCategory(db.Model):
    """Model for financial transaction categories"""
    __tablename__ = 'financial_categories'
    
    id = db.Column(Integer, primary_key=True)
    name = db.Column(String(100), nullable=False, unique=True)
    category_type = db.Column(String(20), nullable=False)  # 'income', 'expense'
    description = db.Column(Text)
    color = db.Column(String(7))  # Hex color code
    active = db.Column(Boolean, default=True)
    created_at = db.Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    transactions = relationship("Transaction", back_populates="category")

class Transaction(db.Model):
    """Model for financial transactions"""
    __tablename__ = 'transactions'
    
    id = db.Column(Integer, primary_key=True)
    description = db.Column(String(200), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    transaction_type = db.Column(String(20), nullable=False)  # 'income', 'expense'
    category_id = db.Column(Integer, ForeignKey('financial_categories.id'), nullable=False)
    transaction_date = db.Column(Date, nullable=False, default=date.today)
    payment_method = db.Column(String(50))  # 'cash', 'check', 'transfer', 'card'
    reference_number = db.Column(String(50))  # Check number, receipt number, etc.
    member_id = db.Column(Integer, ForeignKey('members.id'))  # Optional: who made the transaction
    notes = db.Column(Text)
    created_by = db.Column(Integer, ForeignKey('members.id'), nullable=False)
    created_at = db.Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    category = relationship("FinancialCategory", back_populates="transactions")
    member = relationship("Member", foreign_keys=[member_id])
    created_by_member = relationship("Member", foreign_keys=[created_by])

class SystemConfig(db.Model):
    """Model for system configuration settings"""
    __tablename__ = 'system_config'
    
    id = db.Column(Integer, primary_key=True)
    config_key = db.Column(String(100), nullable=False, unique=True)
    config_value = db.Column(Text)
    config_type = db.Column(String(20), default='string')  # 'string', 'number', 'boolean', 'json'
    description = db.Column(Text)
    category = db.Column(String(50), default='general')  # 'general', 'club', 'finance', 'reports'
    is_public = db.Column(Boolean, default=False)  # Can be viewed by non-admin users
    created_at = db.Column(DateTime, default=datetime.utcnow)
    updated_at = db.Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Unit(db.Model):
    """Model for club units (groups of pathfinders)"""
    __tablename__ = 'units'
    
    id = db.Column(Integer, primary_key=True)
    name = db.Column(String(100), nullable=False, unique=True)
    motto = db.Column(String(200))
    color = db.Column(String(50))
    leader_id = db.Column(Integer, ForeignKey('members.id'))
    counselor_id = db.Column(Integer, ForeignKey('members.id'))
    description = db.Column(Text)
    active = db.Column(Boolean, default=True)
    created_at = db.Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    leader = relationship("Member", foreign_keys=[leader_id])
    counselor = relationship("Member", foreign_keys=[counselor_id])
    members = relationship("UnitMember", back_populates="unit", cascade="all, delete-orphan")
    performance_records = relationship("UnitMemberPerformance", back_populates="unit", cascade="all, delete-orphan")

class UnitMember(db.Model):
    """Model linking members to units"""
    __tablename__ = 'unit_members'
    
    id = db.Column(Integer, primary_key=True)
    unit_id = db.Column(Integer, ForeignKey('units.id'), nullable=False)
    member_id = db.Column(Integer, ForeignKey('members.id'), nullable=False)
    role = db.Column(String(50), default='member')  # 'member', 'captain', 'secretary'
    join_date = db.Column(Date, default=date.today)
    active = db.Column(Boolean, default=True)
    
    # Relationships
    unit = relationship("Unit", back_populates="members")
    member = relationship("Member")

class UnitMemberPerformance(db.Model):
    """Model for tracking pathfinder performance within their unit"""
    __tablename__ = 'unit_member_performance'
    
    id = db.Column(Integer, primary_key=True)
    unit_id = db.Column(Integer, ForeignKey('units.id'), nullable=False)
    member_id = db.Column(Integer, ForeignKey('members.id'), nullable=False)
    evaluation_date = db.Column(Date, nullable=False, default=date.today)
    attendance_score = db.Column(Integer, default=0)  # 0-10
    participation_score = db.Column(Integer, default=0)  # 0-10
    uniform_score = db.Column(Integer, default=0)  # 0-10
    behavior_score = db.Column(Integer, default=0)  # 0-10
    memorization_score = db.Column(Integer, default=0)  # 0-10 (ideais, lema, etc)
    activities_completed = db.Column(Integer, default=0)
    notes = db.Column(Text)
    evaluated_by = db.Column(Integer, ForeignKey('members.id'))
    created_at = db.Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    unit = relationship("Unit", back_populates="performance_records")
    member = relationship("Member", foreign_keys=[member_id])
    evaluator = relationship("Member", foreign_keys=[evaluated_by])

class ClubInfo(db.Model):
    """Model for club information"""
    __tablename__ = 'club_info'
    
    id = db.Column(Integer, primary_key=True)
    name = db.Column(String(100), nullable=False)
    region = db.Column(String(100))
    district = db.Column(String(100))
    church = db.Column(String(100))
    address = db.Column(Text)
    phone = db.Column(String(20))
    email = db.Column(String(100))
    foundation_date = db.Column(Date)
    director_id = db.Column(Integer, ForeignKey('members.id'))
    vice_director_id = db.Column(Integer, ForeignKey('members.id'))
    secretary_id = db.Column(Integer, ForeignKey('members.id'))
    treasurer_id = db.Column(Integer, ForeignKey('members.id'))
    logo_url = db.Column(String(255))
    active = db.Column(Boolean, default=True)
    created_at = db.Column(DateTime, default=datetime.utcnow)
    updated_at = db.Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    director = relationship("Member", foreign_keys=[director_id])
    vice_director = relationship("Member", foreign_keys=[vice_director_id])
    secretary = relationship("Member", foreign_keys=[secretary_id])
    treasurer = relationship("Member", foreign_keys=[treasurer_id])

class User(db.Model):
    """Model for system users with authentication and roles"""
    __tablename__ = 'users'
    
    id = db.Column(Integer, primary_key=True)
    username = db.Column(String(64), unique=True, nullable=False)
    email = db.Column(String(120), unique=True, nullable=False)
    password_hash = db.Column(String(256))
    full_name = db.Column(String(100))
    role = db.Column(String(20), default='user')  # 'admin', 'user', 'viewer'
    member_id = db.Column(Integer, ForeignKey('members.id'))  # Link to member if applicable
    active = db.Column(Boolean, default=True)
    last_login = db.Column(DateTime)
    created_at = db.Column(DateTime, default=datetime.utcnow)
    updated_at = db.Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    member = relationship("Member")
    permissions = relationship("UserPermission", back_populates="user", cascade="all, delete-orphan")
    
    def has_permission(self, module, action='view'):
        """Check if user has permission for a specific module and action"""
        if self.role == 'admin':
            return True
        for perm in self.permissions:
            if perm.module == module:
                if action == 'view' and perm.can_view:
                    return True
                if action == 'create' and perm.can_create:
                    return True
                if action == 'edit' and perm.can_edit:
                    return True
                if action == 'delete' and perm.can_delete:
                    return True
        return False

class UserPermission(db.Model):
    """Model for user permissions on different modules"""
    __tablename__ = 'user_permissions'
    
    id = db.Column(Integer, primary_key=True)
    user_id = db.Column(Integer, ForeignKey('users.id'), nullable=False)
    module = db.Column(String(50), nullable=False)  # 'members', 'finance', 'secretaria', 'classes', etc.
    can_view = db.Column(Boolean, default=True)
    can_create = db.Column(Boolean, default=False)
    can_edit = db.Column(Boolean, default=False)
    can_delete = db.Column(Boolean, default=False)
    created_at = db.Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="permissions")

class BibleReadingPlan(db.Model):
    """Model for annual bible reading plan"""
    __tablename__ = 'bible_reading_plans'
    
    id = db.Column(Integer, primary_key=True)
    reading_date = db.Column(Date, nullable=False, unique=True)
    books_chapters = db.Column(String(200), nullable=False)  # Ex: "Genesis 1-3"
    is_special = db.Column(Boolean, default=False)
    created_at = db.Column(DateTime, default=datetime.utcnow)

class MemberBibleProgress(db.Model):
    """Model for member's progress in bible reading"""
    __tablename__ = 'member_bible_progress'
    
    id = db.Column(Integer, primary_key=True)
    member_id = db.Column(Integer, ForeignKey('members.id'), nullable=False)
    reading_id = db.Column(Integer, ForeignKey('bible_reading_plans.id'), nullable=False)
    completed = db.Column(Boolean, default=False)
    completed_date = db.Column(DateTime)
    
    # Relationships
    member = relationship("Member")
    reading = relationship("BibleReadingPlan")
