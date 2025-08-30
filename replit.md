# Pathfinder Club Management System

## Overview

This is a Flask-based web application designed to manage a Pathfinder Club (Clube de Desbravadores). The system tracks members, progressive classes, specialties, spiritual activities, and ceremonies for a youth organization. It provides a comprehensive dashboard for club leaders to manage all aspects of club operations, from member registration to progress tracking and ceremony planning.

## User Preferences

Preferred communication style: Simple, everyday language.

## System Architecture

### Backend Framework
- **Flask**: Lightweight Python web framework chosen for rapid development and simplicity
- **SQLAlchemy**: ORM for database operations with declarative base model design
- **Flask-SQLAlchemy**: Flask integration for SQLAlchemy providing application context management

### Database Design
- **SQLite**: Default database for development (configurable via DATABASE_URL environment variable)
- **PostgreSQL-ready**: Connection pooling and engine options configured for production PostgreSQL deployment
- **Model Structure**: Comprehensive relational model covering members, classes, specialties, spiritual activities, and ceremonies
- **Relationships**: Proper foreign key relationships with cascade delete options for data integrity

### Frontend Architecture
- **Server-side rendering**: Traditional Flask templating with Jinja2
- **Bootstrap 5**: Modern responsive UI framework for consistent styling
- **Custom CSS**: Pathfinder-themed color scheme and branding
- **Progressive Enhancement**: JavaScript for enhanced UX (tooltips, form validation, auto-alerts)

### Application Structure
- **Modular Design**: Separate files for models, routes, and application factory
- **Template Inheritance**: Base template with consistent navigation and layout
- **Route Organization**: RESTful URL patterns for different functional areas (members, classes, specialties, spiritual activities)

### Key Features
- **Member Management**: Registration and tracking of Pathfinders, leaders, and instructors
- **Progressive Classes**: Management of advancement through Friend, Companion, Explorer, etc.
- **Specialties System**: Tracking specialty badge progress across different categories
- **Spiritual Activities**: Bible year reading, contests, and other spiritual development tracking
- **Ceremony Planning**: Investment ceremony management and candidate tracking
- **Reporting**: Member statistics and progress reports

### Security & Configuration
- **Environment-based Configuration**: Sensitive data managed through environment variables
- **Session Management**: Flask session handling with configurable secret key
- **Proxy Support**: ProxyFix middleware for deployment behind reverse proxies

## External Dependencies

### Core Framework Dependencies
- **Flask**: Web application framework
- **Flask-SQLAlchemy**: Database ORM integration
- **SQLAlchemy**: Database toolkit and ORM
- **Werkzeug**: WSGI toolkit (includes ProxyFix middleware)

### Frontend Dependencies (CDN-based)
- **Bootstrap 5.3.0**: CSS framework for responsive design
- **Font Awesome 6.4.0**: Icon library for UI elements
- **Bootstrap JavaScript**: Interactive components (dropdowns, modals, tooltips)

### Database Support
- **SQLite**: Default embedded database (no additional dependencies)
- **PostgreSQL**: Production database option (requires psycopg2 or similar driver when deployed)

### Development Dependencies
- **Python logging**: Built-in logging configuration for debugging
- **Flask debug mode**: Development server with auto-reload capability

The application is designed to be deployment-ready for platforms like Replit, with environment variable configuration and database flexibility supporting both development and production environments.

## Recent Changes

### Financial Management System Implementation (August 2025)
- **Financial Transaction Management**: Added comprehensive system for tracking club income and expenses
- **Financial Categories**: Implemented categorization system with predefined income/expense categories (Dízimos, Ofertas, Material Didático, etc.)
- **Financial Dashboard**: Created overview with balance summaries, recent transactions, and quick actions
- **Financial Reports**: Built monthly breakdown reports and category analysis with print/export options
- **Payment Methods**: Support for cash, check, transfer, and card payment tracking
- **Member Integration**: Optional linking of transactions to specific members

### System Configuration Module
- **SystemConfig Model**: Added flexible configuration system for club settings
- **Configuration Categories**: Organized settings into club, finance, reports, and general categories
- **Default Initialization**: Automatic setup of basic club and financial configurations
- **Administrative Interface**: Web-based configuration management panel

### Database Schema Enhancements
- **Transaction Model**: Complete financial transaction tracking with amounts, dates, categories, and payment methods
- **FinancialCategory Model**: Categorization system with color coding and type classification
- **Enhanced Relationships**: Proper foreign key relationships between financial models and existing member system
- **Data Integrity**: Cascade options and constraints for financial data consistency

### User Interface Improvements
- **Financial Navigation**: Added Tesouraria dropdown menu with all financial functions
- **Configuration Menu**: System configuration access through main navigation
- **Template Organization**: Structured templates in finance/ and config/ directories
- **Form Enhancements**: Advanced transaction forms with category filtering and member selection
- **Responsive Design**: Mobile-friendly financial interfaces with Bootstrap 5 components

### Technical Architecture Updates
- **Route Organization**: Comprehensive financial routes with proper URL patterns
- **Template Context**: Global date availability for all templates
- **Error Handling**: Robust error management for financial operations
- **Initialization Routes**: Automated setup for financial categories and system configuration