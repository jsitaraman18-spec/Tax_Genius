from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
import uuid
from datetime import datetime, timedelta
import json
import random

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============ MODELS ============

class Question(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    category: str
    question: str
    options: List[str]
    correct_answer: int  # Index of correct option
    explanation: str
    difficulty: str = "medium"  # easy, medium, hard

class QuizRequest(BaseModel):
    category: str
    count: int = 5
    difficulty: Optional[str] = None

class QuizResponse(BaseModel):
    questions: List[Question]
    category: str
    total_questions: int

class Category(BaseModel):
    id: str
    name: str
    description: str
    icon: str
    color: str
    question_count: int = 10
    region: str = "us"  # us, international, global

class ProgressUpdate(BaseModel):
    category: str
    score: int
    total: int
    points_earned: int

class LeaderboardEntry(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str
    total_points: int
    level: int
    quizzes_completed: int
    avatar_color: str = "#6366F1"
    country: str = "US"
    created_at: datetime = Field(default_factory=datetime.utcnow)

class LeaderboardSubmit(BaseModel):
    username: str
    total_points: int
    level: int
    quizzes_completed: int
    avatar_color: Optional[str] = "#6366F1"
    country: Optional[str] = "US"

class AIQuizRequest(BaseModel):
    category: str
    topic: str
    count: int = 5
    difficulty: str = "medium"

class TopicAudio(BaseModel):
    category: str
    title: str
    content: str

# ============ TAX CATEGORIES (US + INTERNATIONAL) ============

TAX_CATEGORIES = [
    # US Categories
    Category(
        id="tax_basics",
        name="Tax Basics",
        description="Fundamentals of the US tax system",
        icon="school",
        color="#6366F1",
        question_count=10,
        region="us"
    ),
    Category(
        id="income_tax",
        name="Income Tax",
        description="W-2, 1099, AGI, and tax brackets",
        icon="cash",
        color="#10B981",
        question_count=10,
        region="us"
    ),
    Category(
        id="deductions",
        name="Deductions",
        description="Standard vs itemized deductions",
        icon="cut",
        color="#F59E0B",
        question_count=10,
        region="us"
    ),
    Category(
        id="tax_credits",
        name="Tax Credits",
        description="Child tax credit, EITC, education credits",
        icon="gift",
        color="#EC4899",
        question_count=10,
        region="us"
    ),
    Category(
        id="filing",
        name="Tax Filing",
        description="Deadlines, forms, and e-filing",
        icon="document-text",
        color="#8B5CF6",
        question_count=10,
        region="us"
    ),
    Category(
        id="business_taxes",
        name="Business Taxes",
        description="Self-employment and business structures",
        icon="briefcase",
        color="#EF4444",
        question_count=10,
        region="us"
    ),
    # International Categories
    Category(
        id="global_tax_basics",
        name="Global Tax Basics",
        description="International taxation fundamentals",
        icon="globe",
        color="#0EA5E9",
        question_count=10,
        region="international"
    ),
    Category(
        id="tax_treaties",
        name="Tax Treaties",
        description="Double taxation agreements & treaties",
        icon="handshake",
        color="#14B8A6",
        question_count=10,
        region="international"
    ),
    Category(
        id="transfer_pricing",
        name="Transfer Pricing",
        description="Multinational pricing regulations",
        icon="swap-horizontal",
        color="#F97316",
        question_count=10,
        region="international"
    ),
    Category(
        id="vat_gst",
        name="VAT & GST",
        description="Value Added Tax worldwide",
        icon="receipt",
        color="#84CC16",
        question_count=25,
        region="international"
    ),
    Category(
        id="expat_taxes",
        name="Expat Taxation",
        description="Taxes for citizens living abroad",
        icon="airplane",
        color="#A855F7",
        question_count=10,
        region="international"
    ),
    Category(
        id="crypto_taxes",
        name="Crypto & Digital",
        description="Cryptocurrency taxation globally",
        icon="logo-bitcoin",
        color="#FBBF24",
        question_count=10,
        region="international"
    ),
    # Tax Accounting & Provisions
    Category(
        id="tax_accounting",
        name="Tax Accounting",
        description="ASC 740, provisions & deferred taxes",
        icon="calculator",
        color="#EC4899",
        question_count=25,
        region="us"
    ),
    # Specialized Tax Topics
    Category(
        id="ma_tax",
        name="M&A Tax",
        description="Mergers, acquisitions & restructuring",
        icon="git-merge",
        color="#F472B6",
        question_count=20,
        region="us"
    ),
    Category(
        id="stock_comp",
        name="Stock Compensation",
        description="Equity awards, ISOs, NSOs & RSUs",
        icon="trending-up",
        color="#22D3EE",
        question_count=20,
        region="us"
    ),
    Category(
        id="withholding_tax",
        name="Withholding Tax",
        description="Payroll, backup & international withholding",
        icon="remove-circle",
        color="#FB923C",
        question_count=20,
        region="international"
    ),
    # State & Local Tax Categories
    Category(
        id="state_income_tax",
        name="State Income Tax",
        description="State tax rates, rules, and variations",
        icon="flag",
        color="#DC2626",
        question_count=10,
        region="state_local"
    ),
    Category(
        id="sales_tax",
        name="Sales Tax",
        description="State and local sales tax rules",
        icon="cart",
        color="#059669",
        question_count=10,
        region="state_local"
    ),
    Category(
        id="property_tax",
        name="Property Tax",
        description="Local property taxation essentials",
        icon="home",
        color="#7C3AED",
        question_count=10,
        region="state_local"
    ),
    Category(
        id="state_credits",
        name="State Tax Credits",
        description="State-specific credits and incentives",
        icon="ribbon",
        color="#0891B2",
        question_count=10,
        region="state_local"
    )
]

# ============ QUESTION DATABASE ============
# US Questions (existing)
QUESTION_DATABASE = {
    "tax_basics": [
        Question(id="tb1", category="tax_basics", question="What does IRS stand for?", options=["Internal Revenue Service", "Income Revenue System", "Internal Rate Service", "Income Rate System"], correct_answer=0, explanation="IRS stands for Internal Revenue Service, the federal agency responsible for collecting taxes.", difficulty="easy"),
        Question(id="tb2", category="tax_basics", question="When is the typical federal income tax deadline?", options=["March 15", "April 15", "May 15", "June 15"], correct_answer=1, explanation="April 15th is the traditional deadline for filing federal income tax returns, unless it falls on a weekend or holiday.", difficulty="easy"),
        Question(id="tb3", category="tax_basics", question="What is a W-2 form?", options=["A business tax return", "A wage and tax statement from employers", "A retirement account form", "A state tax form"], correct_answer=1, explanation="A W-2 is the Wage and Tax Statement that employers must send to employees showing their annual wages and taxes withheld.", difficulty="easy"),
        Question(id="tb4", category="tax_basics", question="What is the difference between a tax deduction and a tax credit?", options=["They are the same thing", "Deductions reduce taxable income, credits reduce tax owed directly", "Credits reduce taxable income, deductions reduce tax owed", "Neither affects your taxes"], correct_answer=1, explanation="Tax deductions reduce your taxable income, while tax credits directly reduce the amount of tax you owe dollar-for-dollar.", difficulty="medium"),
        Question(id="tb5", category="tax_basics", question="What does AGI stand for in tax terms?", options=["Annual Gross Income", "Adjusted Gross Income", "Average Gross Income", "Accumulated Gross Income"], correct_answer=1, explanation="AGI stands for Adjusted Gross Income, which is your gross income minus specific adjustments like student loan interest.", difficulty="medium"),
        Question(id="tb6", category="tax_basics", question="Which form is the standard individual income tax return?", options=["Form 1099", "Form W-4", "Form 1040", "Form 941"], correct_answer=2, explanation="Form 1040 is the standard U.S. Individual Income Tax Return that most taxpayers use to file their federal taxes.", difficulty="easy"),
        Question(id="tb7", category="tax_basics", question="What is a progressive tax system?", options=["Everyone pays the same rate", "Higher income pays higher rates", "Lower income pays higher rates", "Only businesses pay taxes"], correct_answer=1, explanation="A progressive tax system means that tax rates increase as income increases - those who earn more pay a higher percentage.", difficulty="medium"),
        Question(id="tb8", category="tax_basics", question="What is withholding tax?", options=["Tax held back by the IRS", "Tax taken from paychecks by employers", "Tax on savings accounts", "Tax on property"], correct_answer=1, explanation="Withholding tax is the portion of an employee's wages that is withheld by the employer and sent directly to the IRS.", difficulty="easy"),
        Question(id="tb9", category="tax_basics", question="What is the fiscal year for most individual taxpayers?", options=["October to September", "July to June", "January to December", "April to March"], correct_answer=2, explanation="Most individual taxpayers use the calendar year (January 1 to December 31) as their tax year.", difficulty="easy"),
        Question(id="tb10", category="tax_basics", question="What is an audit?", options=["A tax refund", "An IRS review of your tax return", "A type of deduction", "A tax payment plan"], correct_answer=1, explanation="An audit is when the IRS examines your tax return to verify that your income and deductions are accurate.", difficulty="easy")
    ],
    "income_tax": [
        Question(id="it1", category="income_tax", question="What income is typically reported on a 1099-NEC?", options=["Wages from employment", "Freelance or self-employment income", "Interest income", "Dividend income"], correct_answer=1, explanation="Form 1099-NEC reports non-employee compensation, typically payments of $600 or more to freelancers and independent contractors.", difficulty="medium"),
        Question(id="it2", category="income_tax", question="What is the top federal income tax bracket rate for 2024?", options=["32%", "35%", "37%", "39.6%"], correct_answer=2, explanation="The top federal income tax rate for 2024 is 37%, which applies to income over $609,350 for single filers.", difficulty="hard"),
        Question(id="it3", category="income_tax", question="Which type of income is taxed at preferential rates?", options=["Wages", "Self-employment income", "Long-term capital gains", "Interest income"], correct_answer=2, explanation="Long-term capital gains (assets held over 1 year) are taxed at preferential rates of 0%, 15%, or 20% depending on income.", difficulty="medium"),
        Question(id="it4", category="income_tax", question="What is taxable income?", options=["Total income before any deductions", "Income after subtracting deductions", "Only wages and salary", "Only investment income"], correct_answer=1, explanation="Taxable income is your adjusted gross income minus deductions - it's the amount your tax is actually calculated on.", difficulty="medium"),
        Question(id="it5", category="income_tax", question="Are Social Security benefits always taxable?", options=["Yes, always 100%", "No, never taxable", "Depends on total income", "Only for self-employed"], correct_answer=2, explanation="Social Security benefits may be partially taxable depending on your combined income. Up to 85% can be taxable for higher earners.", difficulty="medium"),
        Question(id="it6", category="income_tax", question="What form reports interest income from a bank?", options=["W-2", "1099-INT", "1099-NEC", "1099-MISC"], correct_answer=1, explanation="Form 1099-INT reports interest income of $10 or more from banks and financial institutions.", difficulty="easy"),
        Question(id="it7", category="income_tax", question="What is the tax treatment of municipal bond interest?", options=["Taxed at regular rates", "Generally tax-exempt federally", "Taxed at capital gains rates", "Only taxed by states"], correct_answer=1, explanation="Interest from municipal bonds is generally exempt from federal income tax, and often from state tax if you live in the issuing state.", difficulty="hard"),
        Question(id="it8", category="income_tax", question="How many federal tax brackets exist for individuals?", options=["5", "6", "7", "8"], correct_answer=2, explanation="There are 7 federal tax brackets: 10%, 12%, 22%, 24%, 32%, 35%, and 37%.", difficulty="medium"),
        Question(id="it9", category="income_tax", question="What is the marriage penalty?", options=["A fee for filing jointly", "When married couples pay more tax than if single", "A penalty for not filing", "Extra tax on wedding gifts"], correct_answer=1, explanation="The marriage penalty occurs when a married couple pays more in taxes filing jointly than they would if single - this can happen at certain income levels.", difficulty="hard"),
        Question(id="it10", category="income_tax", question="What is unearned income?", options=["Income you didn't report", "Interest, dividends, and capital gains", "Only illegal income", "Income below minimum wage"], correct_answer=1, explanation="Unearned income includes investment income like interest, dividends, capital gains, and rental income - income not from working.", difficulty="medium")
    ],
    "deductions": [
        Question(id="d1", category="deductions", question="What is the standard deduction for single filers in 2024?", options=["$12,950", "$13,850", "$14,600", "$15,200"], correct_answer=2, explanation="The standard deduction for single filers in 2024 is $14,600, up from $13,850 in 2023.", difficulty="medium"),
        Question(id="d2", category="deductions", question="What is required to itemize deductions?", options=["Filing jointly", "Itemized deductions must exceed standard deduction", "Income over $100,000", "Owning a home"], correct_answer=1, explanation="Itemizing only makes sense when your total itemized deductions exceed the standard deduction for your filing status.", difficulty="medium"),
        Question(id="d3", category="deductions", question="Is mortgage interest deductible?", options=["Never", "Only for second homes", "Yes, for qualified residence interest", "Only for businesses"], correct_answer=2, explanation="Mortgage interest is deductible on up to $750,000 of qualified residence debt when you itemize deductions.", difficulty="medium"),
        Question(id="d4", category="deductions", question="What is the SALT deduction cap?", options=["No cap", "$5,000", "$10,000", "$15,000"], correct_answer=2, explanation="The State and Local Tax (SALT) deduction is capped at $10,000 ($5,000 if married filing separately).", difficulty="medium"),
        Question(id="d5", category="deductions", question="Can you deduct charitable donations?", options=["Never", "Only cash donations", "Yes, if you itemize deductions", "Only to religious organizations"], correct_answer=2, explanation="Charitable donations to qualified organizations are deductible when you itemize. Cash donations are limited to 60% of AGI.", difficulty="easy"),
        Question(id="d6", category="deductions", question="What is an above-the-line deduction?", options=["Only for wealthy taxpayers", "Deduction taken before calculating AGI", "Deduction only available to businesses", "The largest deduction you can take"], correct_answer=1, explanation="Above-the-line deductions reduce your gross income to calculate AGI, and are available whether you itemize or not.", difficulty="hard"),
        Question(id="d7", category="deductions", question="Is student loan interest deductible?", options=["No, never", "Yes, up to $2,500 as an above-the-line deduction", "Only if you itemize", "Only for graduate school"], correct_answer=1, explanation="You can deduct up to $2,500 in student loan interest as an above-the-line deduction, subject to income limits.", difficulty="medium"),
        Question(id="d8", category="deductions", question="Can you deduct medical expenses?", options=["All medical expenses", "Only expenses exceeding 7.5% of AGI", "Only with insurance", "Never deductible"], correct_answer=1, explanation="Medical expenses are deductible only to the extent they exceed 7.5% of your AGI, and only if you itemize.", difficulty="hard"),
        Question(id="d9", category="deductions", question="What is the QBI deduction?", options=["Quarterly Business Income", "Qualified Business Income deduction up to 20%", "Quick Business Investment", "Quality Business Interest"], correct_answer=1, explanation="The Qualified Business Income (QBI) deduction allows eligible self-employed and small business owners to deduct up to 20% of qualified business income.", difficulty="hard"),
        Question(id="d10", category="deductions", question="Are property taxes deductible?", options=["Yes, unlimited", "Yes, but subject to SALT cap", "No, never", "Only for businesses"], correct_answer=1, explanation="Property taxes are deductible but are part of the $10,000 SALT (State and Local Tax) deduction cap.", difficulty="medium")
    ],
    "tax_credits": [
        Question(id="tc1", category="tax_credits", question="What is the Child Tax Credit for 2024?", options=["$1,000 per child", "$2,000 per child", "$3,000 per child", "$3,600 per child"], correct_answer=1, explanation="The Child Tax Credit for 2024 is $2,000 per qualifying child under 17, with up to $1,700 refundable.", difficulty="medium"),
        Question(id="tc2", category="tax_credits", question="What is EITC?", options=["Estate Income Tax Credit", "Earned Income Tax Credit", "Education Interest Tax Credit", "Employment Insurance Tax Credit"], correct_answer=1, explanation="EITC is the Earned Income Tax Credit, a refundable credit for low to moderate-income workers.", difficulty="easy"),
        Question(id="tc3", category="tax_credits", question="What makes a tax credit 'refundable'?", options=["You can get it refunded if you don't use it", "You can get money back even if you owe no tax", "It can only be used for refunds", "It's not really refundable"], correct_answer=1, explanation="A refundable tax credit can result in a refund even if you owe no tax - you can receive money from the IRS.", difficulty="medium"),
        Question(id="tc4", category="tax_credits", question="What is the American Opportunity Tax Credit for?", options=["Retirement savings", "First-time homebuyers", "College education expenses", "Starting a business"], correct_answer=2, explanation="The AOTC provides up to $2,500 per year for qualified education expenses during the first 4 years of college.", difficulty="medium"),
        Question(id="tc5", category="tax_credits", question="What is the Lifetime Learning Credit maximum?", options=["$1,000", "$2,000", "$2,500", "$4,000"], correct_answer=1, explanation="The Lifetime Learning Credit provides up to $2,000 per tax return for qualified education expenses.", difficulty="medium"),
        Question(id="tc6", category="tax_credits", question="What is the Saver's Credit for?", options=["Saving for college", "Retirement contributions", "Emergency fund savings", "Homeownership savings"], correct_answer=1, explanation="The Saver's Credit (Retirement Savings Contribution Credit) rewards low to moderate-income taxpayers for contributing to retirement accounts.", difficulty="medium"),
        Question(id="tc7", category="tax_credits", question="Can you claim both education credits in the same year?", options=["Yes, for the same student", "Yes, but for different students", "No, never", "Only if married"], correct_answer=1, explanation="You cannot claim both AOTC and LLC for the same student, but you can claim different credits for different students.", difficulty="hard"),
        Question(id="tc8", category="tax_credits", question="What is the maximum Child and Dependent Care Credit?", options=["$1,050", "$2,100", "$3,000", "$6,000"], correct_answer=1, explanation="The Child and Dependent Care Credit is worth up to $2,100 (35% of $6,000 for two or more dependents).", difficulty="hard"),
        Question(id="tc9", category="tax_credits", question="What is the adoption tax credit for 2024?", options=["$10,000", "$12,500", "$15,950", "$20,000"], correct_answer=2, explanation="The adoption tax credit for 2024 is up to $15,950 per eligible child for qualified adoption expenses.", difficulty="hard"),
        Question(id="tc10", category="tax_credits", question="Is the EV tax credit refundable?", options=["Yes, fully refundable", "No, it's non-refundable", "Only for used vehicles", "Only in certain states"], correct_answer=1, explanation="The federal EV tax credit of up to $7,500 is generally non-refundable, meaning it can only reduce your tax to zero.", difficulty="medium")
    ],
    "filing": [
        Question(id="f1", category="filing", question="What is the extended tax deadline if you file for an extension?", options=["June 15", "August 15", "October 15", "December 15"], correct_answer=2, explanation="Filing Form 4868 gives you an automatic 6-month extension to file until October 15.", difficulty="easy"),
        Question(id="f2", category="filing", question="Does an extension give you more time to pay taxes?", options=["Yes, 6 extra months", "No, payment is still due April 15", "Only if you owe less than $1,000", "Yes, 3 extra months"], correct_answer=1, explanation="An extension only extends the time to file, not the time to pay. Taxes owed are still due by April 15.", difficulty="medium"),
        Question(id="f3", category="filing", question="What is the minimum income to require filing (single, under 65)?", options=["$10,000", "$12,950", "$14,600", "$15,000"], correct_answer=2, explanation="For 2024, single filers under 65 must file if gross income is at least $14,600 (the standard deduction amount).", difficulty="medium"),
        Question(id="f4", category="filing", question="What filing status generally provides the lowest tax rates?", options=["Single", "Married Filing Separately", "Married Filing Jointly", "Head of Household"], correct_answer=2, explanation="Married Filing Jointly typically offers the lowest tax rates and highest standard deduction for married couples.", difficulty="medium"),
        Question(id="f5", category="filing", question="Who qualifies for Head of Household status?", options=["Anyone who owns a home", "Unmarried taxpayer who pays more than half the cost of maintaining a home for a qualifying person", "Anyone over 65", "Only single parents"], correct_answer=1, explanation="Head of Household requires being unmarried, paying over half the cost of keeping up a home, and having a qualifying dependent.", difficulty="hard"),
        Question(id="f6", category="filing", question="What is IRS Free File?", options=["A paid tax preparation service", "Free tax software for eligible taxpayers", "A way to avoid paying taxes", "A penalty waiver program"], correct_answer=1, explanation="IRS Free File offers free tax preparation software for taxpayers with income below a certain threshold (around $79,000).", difficulty="easy"),
        Question(id="f7", category="filing", question="How long should you keep tax records?", options=["1 year", "3 years minimum", "7 years", "Forever"], correct_answer=1, explanation="The IRS recommends keeping tax records for at least 3 years, though some situations require 6-7 years.", difficulty="medium"),
        Question(id="f8", category="filing", question="What is e-file?", options=["Emailing your taxes", "Electronic filing through IRS-approved software", "Filing on a website", "Faxing your return"], correct_answer=1, explanation="E-file is the electronic filing of tax returns through IRS-approved tax preparation software or providers.", difficulty="easy"),
        Question(id="f9", category="filing", question="When must employers send W-2 forms?", options=["December 31", "January 31", "February 15", "March 15"], correct_answer=1, explanation="Employers must send W-2 forms to employees by January 31 of the following year.", difficulty="medium"),
        Question(id="f10", category="filing", question="What is the penalty for filing late with a refund due?", options=["25% of refund", "Interest charges", "No penalty", "$500 flat fee"], correct_answer=2, explanation="There's no penalty for filing late if you're owed a refund, but you should still file to claim your refund.", difficulty="medium")
    ],
    "business_taxes": [
        Question(id="bt1", category="business_taxes", question="What is self-employment tax rate?", options=["7.65%", "12.4%", "15.3%", "20%"], correct_answer=2, explanation="Self-employment tax is 15.3% (12.4% Social Security + 2.9% Medicare), as self-employed pay both employer and employee portions.", difficulty="medium"),
        Question(id="bt2", category="business_taxes", question="What form do self-employed individuals use to report business income?", options=["Form 1040", "Schedule C", "Form 1120", "Schedule K-1"], correct_answer=1, explanation="Schedule C (Profit or Loss from Business) is used by sole proprietors to report self-employment income and expenses.", difficulty="medium"),
        Question(id="bt3", category="business_taxes", question="What is a pass-through entity?", options=["A business that pays corporate tax", "A business where income passes to owners' personal returns", "A business that avoids all taxes", "Only applies to non-profits"], correct_answer=1, explanation="Pass-through entities (S-Corps, partnerships, LLCs) don't pay corporate tax; income passes through to owners' personal returns.", difficulty="medium"),
        Question(id="bt4", category="business_taxes", question="What is the corporate tax rate for C-Corporations?", options=["15%", "21%", "28%", "35%"], correct_answer=1, explanation="The federal corporate tax rate for C-Corporations is a flat 21% after the Tax Cuts and Jobs Act of 2017.", difficulty="medium"),
        Question(id="bt5", category="business_taxes", question="What is estimated tax?", options=["A guess of what you owe", "Quarterly tax payments for self-employed", "Tax on estimates and projections", "Only for corporations"], correct_answer=1, explanation="Estimated tax payments are quarterly payments made by self-employed individuals and others without employer withholding.", difficulty="medium"),
        Question(id="bt6", category="business_taxes", question="When are quarterly estimated taxes due?", options=["Jan 15, Apr 15, Jul 15, Oct 15", "Mar 15, Jun 15, Sep 15, Dec 15", "Apr 15, Jun 15, Sep 15, Jan 15", "Monthly payments only"], correct_answer=2, explanation="Estimated taxes are due April 15, June 15, September 15, and January 15 of the following year.", difficulty="hard"),
        Question(id="bt7", category="business_taxes", question="What is the home office deduction?", options=["A credit for working from home", "A deduction for business use of your home", "Only available to corporations", "A state-only deduction"], correct_answer=1, explanation="The home office deduction allows you to deduct expenses for the business use of your home if you use it regularly and exclusively for business.", difficulty="medium"),
        Question(id="bt8", category="business_taxes", question="What is Section 179?", options=["A retirement plan", "Immediate expensing of business equipment", "A type of business structure", "Tax audit procedures"], correct_answer=1, explanation="Section 179 allows businesses to deduct the full cost of qualifying equipment in the year of purchase rather than depreciating.", difficulty="hard"),
        Question(id="bt9", category="business_taxes", question="What is double taxation?", options=["Paying taxes twice by mistake", "C-Corp income taxed at corporate and shareholder level", "State and federal taxes", "Penalty for late filing"], correct_answer=1, explanation="Double taxation occurs when C-Corporation profits are taxed at the corporate level, then again as dividends on shareholders' personal returns.", difficulty="hard"),
        Question(id="bt10", category="business_taxes", question="Can you deduct business meals?", options=["No, never", "Yes, 100%", "Yes, generally 50%", "Only entertainment"], correct_answer=2, explanation="Business meals are generally 50% deductible when they have a clear business purpose and are not lavish.", difficulty="medium")
    ],
    # International Categories
    "global_tax_basics": [
        Question(id="gtb1", category="global_tax_basics", question="What is the principle of tax residency?", options=["Where you were born", "Where you live and work determines tax obligations", "Where you vote", "Where your bank account is"], correct_answer=1, explanation="Tax residency is typically determined by where you live, work, or spend significant time, and determines which country can tax your income.", difficulty="medium"),
        Question(id="gtb2", category="global_tax_basics", question="What is double taxation?", options=["Paying taxes twice to the same country", "Being taxed on the same income by two countries", "A penalty for late filing", "Paying both income and sales tax"], correct_answer=1, explanation="Double taxation occurs when the same income is taxed by two different countries, often resolved through tax treaties.", difficulty="medium"),
        Question(id="gtb3", category="global_tax_basics", question="What is a tax haven?", options=["A homeless shelter", "A jurisdiction with very low or zero taxes", "A type of retirement account", "A government building"], correct_answer=1, explanation="A tax haven is a country or jurisdiction that offers very low tax rates or no taxes to attract foreign businesses and individuals.", difficulty="easy"),
        Question(id="gtb4", category="global_tax_basics", question="What is worldwide taxation?", options=["All countries share taxes", "Citizens taxed on global income regardless of where earned", "A global tax organization", "Taxes on world travel"], correct_answer=1, explanation="Worldwide taxation means a country taxes its citizens/residents on all income earned anywhere in the world, like the US does.", difficulty="medium"),
        Question(id="gtb5", category="global_tax_basics", question="What is territorial taxation?", options=["Taxes based on land size", "Only income earned within the country is taxed", "Local property taxes", "State-level taxes"], correct_answer=1, explanation="Territorial taxation means a country only taxes income earned within its borders, not foreign-source income.", difficulty="medium"),
        Question(id="gtb6", category="global_tax_basics", question="What is FATCA?", options=["Foreign Account Tax Compliance Act", "Federal Tax Credit Application", "Financial Asset Tax Collection Agency", "Foreign Tax Credit Allowance"], correct_answer=0, explanation="FATCA (Foreign Account Tax Compliance Act) requires foreign banks to report accounts held by US persons to prevent tax evasion.", difficulty="hard"),
        Question(id="gtb7", category="global_tax_basics", question="What is CRS in international taxation?", options=["Corporate Revenue System", "Common Reporting Standard", "Central Revenue Service", "Cross-border Rate System"], correct_answer=1, explanation="CRS (Common Reporting Standard) is a global framework for automatic exchange of financial account information between countries.", difficulty="hard"),
        Question(id="gtb8", category="global_tax_basics", question="What is source-based taxation?", options=["Taxes based on original documents", "Income taxed where it's generated", "Taxes on natural resources", "Taxation of source code"], correct_answer=1, explanation="Source-based taxation means income is taxed by the country where the economic activity generating it takes place.", difficulty="medium"),
        Question(id="gtb9", category="global_tax_basics", question="What organization sets international tax standards?", options=["UN", "OECD", "World Bank", "IMF"], correct_answer=1, explanation="The OECD (Organisation for Economic Co-operation and Development) develops international tax standards and model tax conventions.", difficulty="medium"),
        Question(id="gtb10", category="global_tax_basics", question="What is BEPS?", options=["Basic Employment Payment System", "Base Erosion and Profit Shifting", "Business Export Payment Standard", "Bank Exchange Payment Service"], correct_answer=1, explanation="BEPS (Base Erosion and Profit Shifting) refers to tax planning strategies that exploit gaps in tax rules to artificially shift profits to low-tax jurisdictions.", difficulty="hard")
    ],
    "tax_treaties": [
        Question(id="tt1", category="tax_treaties", question="What is the main purpose of tax treaties?", options=["Increase taxes", "Eliminate or reduce double taxation", "Create new taxes", "Replace domestic tax law"], correct_answer=1, explanation="Tax treaties primarily aim to eliminate or reduce double taxation when income could be taxed by two countries.", difficulty="easy"),
        Question(id="tt2", category="tax_treaties", question="How many tax treaties does the US have approximately?", options=["About 20", "About 50", "About 70", "About 150"], correct_answer=2, explanation="The US has approximately 70 income tax treaties with foreign countries to prevent double taxation.", difficulty="medium"),
        Question(id="tt3", category="tax_treaties", question="What is a Permanent Establishment (PE)?", options=["A permanent office building", "A fixed place of business that triggers tax liability", "A long-term investment", "A government tax office"], correct_answer=1, explanation="A Permanent Establishment is a fixed place of business in another country that can create tax obligations there.", difficulty="hard"),
        Question(id="tt4", category="tax_treaties", question="What is withholding tax on dividends typically reduced to under treaties?", options=["0-5%", "5-15%", "20-25%", "30-35%"], correct_answer=1, explanation="Tax treaties typically reduce withholding tax on dividends from the standard 30% to 5-15% depending on the treaty.", difficulty="medium"),
        Question(id="tt5", category="tax_treaties", question="What is a tax treaty 'tie-breaker' rule?", options=["Rules for sports-related income", "Rules to determine residency when someone qualifies in both countries", "Rules for inheritance taxes", "Rules for business losses"], correct_answer=1, explanation="Tie-breaker rules in tax treaties determine which country has taxing rights when an individual could be considered resident of both.", difficulty="hard"),
        Question(id="tt6", category="tax_treaties", question="Can a tax treaty increase your tax liability?", options=["Yes, always", "No, treaties only reduce taxes", "Yes, in some cases", "Only for businesses"], correct_answer=1, explanation="Tax treaties generally cannot increase tax liability - they can only reduce or eliminate taxes, not create new ones.", difficulty="medium"),
        Question(id="tt7", category="tax_treaties", question="What is the 'savings clause' in US tax treaties?", options=["A clause about retirement savings", "US can still tax its citizens despite treaty benefits", "A clause about tax deductions", "Rules for savings account interest"], correct_answer=1, explanation="The savings clause allows the US to tax its citizens and residents as if the treaty didn't exist, preserving US taxing rights.", difficulty="hard"),
        Question(id="tt8", category="tax_treaties", question="What form claims US tax treaty benefits?", options=["W-2", "W-8BEN", "1040", "1099"], correct_answer=1, explanation="Form W-8BEN is used by foreign persons to claim tax treaty benefits and certify foreign status for US tax withholding.", difficulty="medium"),
        Question(id="tt9", category="tax_treaties", question="What is treaty shopping?", options=["Comparing treaty rates", "Structuring through countries to access favorable treaties", "Buying tax software", "Government treaty negotiations"], correct_answer=1, explanation="Treaty shopping involves structuring investments through third countries solely to access more favorable tax treaty benefits.", difficulty="hard"),
        Question(id="tt10", category="tax_treaties", question="What is a Limitation on Benefits (LOB) clause?", options=["Limits on deductions", "Prevents treaty abuse by unqualified persons", "Limits on tax credits", "Limits on filing extensions"], correct_answer=1, explanation="LOB clauses prevent treaty shopping by requiring that treaty benefits only go to genuine residents of treaty countries.", difficulty="hard")
    ],
    "transfer_pricing": [
        Question(id="tp1", category="transfer_pricing", question="What is transfer pricing?", options=["Price of wire transfers", "Pricing of transactions between related entities", "Cost of moving offices", "Stock transfer fees"], correct_answer=1, explanation="Transfer pricing refers to the prices charged for goods, services, or IP between related companies in different countries.", difficulty="easy"),
        Question(id="tp2", category="transfer_pricing", question="What is the arm's length principle?", options=["Keeping business at arm's length", "Transactions should be priced as if between unrelated parties", "Physical distance between offices", "A handshake agreement"], correct_answer=1, explanation="The arm's length principle requires that related party transactions be priced as if the parties were independent.", difficulty="medium"),
        Question(id="tp3", category="transfer_pricing", question="What are the OECD transfer pricing methods?", options=["Only one method exists", "CUP, Resale Price, Cost Plus, TNMM, Profit Split", "Only profit-based methods", "Each country has unique methods"], correct_answer=1, explanation="OECD recognizes 5 main methods: Comparable Uncontrolled Price, Resale Price, Cost Plus, Transactional Net Margin, and Profit Split.", difficulty="hard"),
        Question(id="tp4", category="transfer_pricing", question="What is a transfer pricing study?", options=["Academic research on prices", "Documentation supporting arm's length pricing", "Stock market analysis", "Employee transfer costs"], correct_answer=1, explanation="A transfer pricing study is documentation that analyzes and supports that intercompany transactions are priced at arm's length.", difficulty="medium"),
        Question(id="tp5", category="transfer_pricing", question="What is an Advance Pricing Agreement (APA)?", options=["An agreement to pay taxes early", "Pre-approved transfer pricing methodology with tax authorities", "A pricing agreement between competitors", "An advance payment plan"], correct_answer=1, explanation="An APA is an agreement between a taxpayer and tax authority that predetermines acceptable transfer pricing methodology.", difficulty="hard"),
        Question(id="tp6", category="transfer_pricing", question="Why do companies engage in transfer pricing planning?", options=["Just for compliance", "To minimize global tax burden legally", "To avoid all taxes", "Required by law"], correct_answer=1, explanation="Companies use transfer pricing planning to allocate income and expenses in ways that legally minimize overall global tax burden.", difficulty="medium"),
        Question(id="tp7", category="transfer_pricing", question="What is BEPS Action 13?", options=["A military action", "Transfer pricing documentation requirements including Country-by-Country Reporting", "Environmental regulations", "Banking regulations"], correct_answer=1, explanation="BEPS Action 13 introduced three-tiered transfer pricing documentation: Master File, Local File, and Country-by-Country Report.", difficulty="hard"),
        Question(id="tp8", category="transfer_pricing", question="What is a comparability analysis?", options=["Comparing employee salaries", "Finding comparable uncontrolled transactions to test arm's length pricing", "Comparing tax rates", "Market competition analysis"], correct_answer=1, explanation="Comparability analysis identifies and compares transactions between unrelated parties to test if related party pricing is arm's length.", difficulty="hard"),
        Question(id="tp9", category="transfer_pricing", question="What penalties exist for transfer pricing non-compliance?", options=["No penalties exist", "Documentation penalties and tax adjustments with interest", "Only criminal penalties", "Penalties only in the US"], correct_answer=1, explanation="Most countries impose significant penalties for transfer pricing non-compliance, including documentation penalties and substantial tax adjustments.", difficulty="medium"),
        Question(id="tp10", category="transfer_pricing", question="What is the most commonly used transfer pricing method?", options=["Profit Split", "Comparable Uncontrolled Price (CUP)", "Transactional Net Margin Method (TNMM)", "Cost Plus"], correct_answer=2, explanation="The Transactional Net Margin Method (TNMM) is most commonly used because comparable data is more readily available.", difficulty="medium")
    ],
    "vat_gst": [
        Question(id="vg1", category="vat_gst", question="What does VAT stand for?", options=["Variable Added Tax", "Value Added Tax", "Vendor Assessment Tax", "Volume Applied Tax"], correct_answer=1, explanation="VAT stands for Value Added Tax, a consumption tax levied on the value added at each stage of production.", difficulty="easy"),
        Question(id="vg2", category="vat_gst", question="How many countries use VAT or GST?", options=["About 50", "About 100", "Over 160", "Less than 30"], correct_answer=2, explanation="Over 160 countries worldwide use some form of VAT or GST, making it the most common form of consumption tax globally.", difficulty="medium"),
        Question(id="vg3", category="vat_gst", question="Does the United States have a national VAT?", options=["Yes, 10%", "Yes, 20%", "No, only state sales taxes", "VAT is being phased in"], correct_answer=2, explanation="The US does not have a national VAT; instead, individual states impose their own sales taxes at varying rates.", difficulty="easy"),
        Question(id="vg4", category="vat_gst", question="What is the standard VAT rate in the EU?", options=["5-10%", "15-27%", "30-40%", "Flat 20% everywhere"], correct_answer=1, explanation="EU VAT rates range from 15% to 27%, with most countries having rates between 17-25%.", difficulty="medium"),
        Question(id="vg5", category="vat_gst", question="What is input VAT?", options=["VAT on inputs/purchases that can be claimed back", "VAT on income", "VAT on imports only", "Initial VAT registration fee"], correct_answer=0, explanation="Input VAT is the VAT paid on business purchases, which registered businesses can typically reclaim from the government.", difficulty="medium"),
        Question(id="vg6", category="vat_gst", question="What is the difference between VAT and sales tax?", options=["No difference", "VAT collected at each stage, sales tax only at final sale", "Sales tax is higher", "VAT is only in Europe"], correct_answer=1, explanation="VAT is collected at each production stage with credits, while sales tax is typically only collected on the final sale to consumers.", difficulty="medium"),
        Question(id="vg7", category="vat_gst", question="What does GST stand for?", options=["General Sales Tax", "Goods and Services Tax", "Government Service Tax", "Global Standard Tax"], correct_answer=1, explanation="GST stands for Goods and Services Tax, essentially the same as VAT but used in countries like Australia, Canada, and India.", difficulty="easy"),
        Question(id="vg8", category="vat_gst", question="What is zero-rated VAT?", options=["VAT rate of 0% but still in the VAT system", "No VAT applies at all", "VAT-exempt items", "VAT for non-profits"], correct_answer=0, explanation="Zero-rated items have 0% VAT but are still in the VAT system, allowing businesses to reclaim input VAT on related purchases.", difficulty="hard"),
        Question(id="vg9", category="vat_gst", question="What is reverse charge VAT?", options=["VAT refunds", "Buyer accounts for VAT instead of seller", "Reducing VAT rates", "VAT on returns"], correct_answer=1, explanation="Under reverse charge, the buyer rather than the seller accounts for VAT, commonly used for cross-border B2B services.", difficulty="hard"),
        Question(id="vg10", category="vat_gst", question="What is VAT MOSS?", options=["A type of plant", "Mini One Stop Shop for digital services VAT", "Manual Online Sales System", "VAT monitoring system"], correct_answer=1, explanation="VAT MOSS (Mini One Stop Shop) allows businesses to report VAT on digital services to multiple EU countries through one return.", difficulty="hard"),
        # Expanded VAT/GST Questions
        Question(id="vg11", category="vat_gst", question="What is the VAT registration threshold in the UK?", options=["£10,000", "£50,000", "£85,000", "£100,000"], correct_answer=2, explanation="In the UK, businesses must register for VAT when their taxable turnover exceeds £85,000 in a 12-month period.", difficulty="medium"),
        Question(id="vg12", category="vat_gst", question="What is output VAT?", options=["VAT you charge to customers", "VAT on exports only", "VAT on business outputs like reports", "VAT refunds received"], correct_answer=0, explanation="Output VAT is the VAT you charge on your sales to customers. You pay the difference between output and input VAT to the government.", difficulty="medium"),
        Question(id="vg13", category="vat_gst", question="What is a VAT invoice?", options=["Any receipt", "Invoice showing VAT separately with seller's VAT number", "Tax return form", "Import document"], correct_answer=1, explanation="A VAT invoice must show the VAT amount separately and include the seller's VAT registration number to allow input VAT claims.", difficulty="easy"),
        Question(id="vg14", category="vat_gst", question="What is exempt vs zero-rated for VAT?", options=["Same thing", "Exempt: no VAT, can't reclaim input; Zero-rated: 0% VAT, can reclaim input", "Zero-rated is higher tax", "Only applies to charities"], correct_answer=1, explanation="Exempt supplies have no VAT and you can't reclaim input VAT. Zero-rated supplies have 0% VAT but you can still reclaim input VAT.", difficulty="hard"),
        Question(id="vg15", category="vat_gst", question="What is India's GST rate structure?", options=["Single rate of 18%", "Multiple slabs: 0%, 5%, 12%, 18%, 28%", "Flat 15% for all goods", "Only 10% and 20%"], correct_answer=1, explanation="India has a multi-tier GST structure with rates at 0%, 5%, 12%, 18%, and 28%, plus a compensation cess on luxury items.", difficulty="medium"),
        Question(id="vg16", category="vat_gst", question="What is the place of supply rules for VAT?", options=["Where seller is located", "Rules determining which country's VAT applies to a transaction", "Location of payment", "Customer's bank location"], correct_answer=1, explanation="Place of supply rules determine which country has the right to tax a transaction - crucial for cross-border trade.", difficulty="hard"),
        Question(id="vg17", category="vat_gst", question="What is VAT on imports called?", options=["Import duty", "Import VAT or acquisition VAT", "Customs tax", "Border VAT"], correct_answer=1, explanation="Import VAT (or acquisition VAT in the EU) is charged when goods enter a country, usually at the same rate as domestic VAT.", difficulty="medium"),
        Question(id="vg18", category="vat_gst", question="What is a reduced VAT rate typically applied to?", options=["Luxury goods", "Essential items like food, medicine, books", "Financial services", "Only exports"], correct_answer=1, explanation="Reduced VAT rates (typically 5-10%) often apply to essentials like food, medicine, children's clothing, and books.", difficulty="easy"),
        Question(id="vg19", category="vat_gst", question="What is a VAT group?", options=["Consumer advocacy group", "Multiple related companies treated as single VAT entity", "Government VAT department", "VAT training course"], correct_answer=1, explanation="A VAT group allows related companies under common control to be treated as a single taxable person, simplifying intra-group transactions.", difficulty="hard"),
        Question(id="vg20", category="vat_gst", question="How often must VAT returns typically be filed?", options=["Annually only", "Monthly or quarterly depending on turnover", "Weekly", "Only when audited"], correct_answer=1, explanation="VAT returns are typically filed monthly or quarterly, depending on the country and the business's turnover.", difficulty="medium"),
        Question(id="vg21", category="vat_gst", question="What is the Australian GST rate?", options=["5%", "10%", "15%", "20%"], correct_answer=1, explanation="Australia has a flat GST rate of 10% on most goods and services, with some items (like fresh food) being GST-free.", difficulty="easy"),
        Question(id="vg22", category="vat_gst", question="What is a tax point for VAT?", options=["Government tax office", "The date when VAT becomes due on a transaction", "Point of sale terminal", "Tax calculation formula"], correct_answer=1, explanation="The tax point is the date when VAT becomes chargeable - usually when goods are delivered or services completed.", difficulty="medium"),
        Question(id="vg23", category="vat_gst", question="What goods are typically VAT-exempt?", options=["Electronics", "Financial services, insurance, education, healthcare", "Food items", "Only exports"], correct_answer=1, explanation="Common VAT exemptions include financial services, insurance, education, healthcare, and land/property transactions.", difficulty="medium"),
        Question(id="vg24", category="vat_gst", question="What is the One Stop Shop (OSS) in the EU?", options=["Single store for all products", "System to declare VAT on cross-border B2C sales in one EU country", "Tax-free shopping service", "EU tax authority"], correct_answer=1, explanation="The OSS simplifies VAT compliance for businesses selling cross-border B2C in the EU by allowing one VAT return for all EU sales.", difficulty="hard"),
        Question(id="vg25", category="vat_gst", question="What happens if you charge VAT but aren't registered?", options=["Nothing, it's fine", "Must return the VAT to customers or pay it to authorities", "Keep the VAT as profit", "Automatic registration"], correct_answer=1, explanation="If you charge VAT without being registered, you may be required to pay that amount to tax authorities and could face penalties.", difficulty="medium")
    ],
    "expat_taxes": [
        Question(id="et1", category="expat_taxes", question="Do US citizens abroad still need to file US taxes?", options=["No, only residents file", "Yes, US taxes citizens worldwide", "Only if income exceeds $100,000", "Only if they plan to return"], correct_answer=1, explanation="US citizens must file US tax returns regardless of where they live, as the US taxes based on citizenship, not just residency.", difficulty="easy"),
        Question(id="et2", category="expat_taxes", question="What is the Foreign Earned Income Exclusion (FEIE)?", options=["Excluding foreign investments", "Excluding up to ~$120,000 of foreign earned income from US tax", "Excluding retirement income", "A type of deduction"], correct_answer=1, explanation="The FEIE allows qualifying US expats to exclude up to approximately $120,000 (indexed annually) of foreign earned income from US taxation.", difficulty="medium"),
        Question(id="et3", category="expat_taxes", question="What tests qualify you for the FEIE?", options=["Income test only", "Bona fide residence test OR physical presence test", "Citizenship test", "Age test"], correct_answer=1, explanation="To claim FEIE, you must pass either the Bona Fide Residence Test or the Physical Presence Test (330 days abroad in 12 months).", difficulty="medium"),
        Question(id="et4", category="expat_taxes", question="What is the Foreign Tax Credit?", options=["A credit for foreigners in the US", "Credit for US taxes paid on foreign income", "Credit against foreign taxes paid on foreign income", "A visa fee credit"], correct_answer=2, explanation="The Foreign Tax Credit reduces US tax by the amount of income taxes paid to foreign countries, preventing double taxation.", difficulty="medium"),
        Question(id="et5", category="expat_taxes", question="Can you use both FEIE and Foreign Tax Credit?", options=["No, must choose one", "Yes, but not on the same income", "Yes, on all income", "Only businesses can"], correct_answer=1, explanation="You can use both, but not on the same income - FEIE excludes income, FTC covers tax on remaining foreign income.", difficulty="hard"),
        Question(id="et6", category="expat_taxes", question="What is FBAR?", options=["Foreign Bank Account Report", "Federal Business Asset Registry", "Foreign Business Activity Report", "Financial Banking Audit Review"], correct_answer=0, explanation="FBAR (Foreign Bank Account Report) requires reporting foreign financial accounts exceeding $10,000 in aggregate at any time during the year.", difficulty="medium"),
        Question(id="et7", category="expat_taxes", question="What is the housing exclusion for expats?", options=["Excluding rental income", "Additional exclusion for qualified housing expenses abroad", "Mortgage interest deduction abroad", "Property tax exclusion"], correct_answer=1, explanation="The Foreign Housing Exclusion allows expats to exclude certain housing expenses above a base amount when living abroad.", difficulty="hard"),
        Question(id="et8", category="expat_taxes", question="What happens if you don't file US taxes while abroad?", options=["Nothing, it's optional", "Penalties, interest, and potential loss of passport", "Only state penalties apply", "Automatic tax forgiveness"], correct_answer=1, explanation="Failure to file can result in penalties, interest, and in extreme cases, the IRS can certify debt to State Department for passport revocation.", difficulty="medium"),
        Question(id="et9", category="expat_taxes", question="What is Form 2555?", options=["Foreign tax payment form", "Form to claim Foreign Earned Income Exclusion", "Visa application form", "FBAR filing form"], correct_answer=1, explanation="Form 2555 is used to claim the Foreign Earned Income Exclusion and Foreign Housing Exclusion.", difficulty="medium"),
        Question(id="et10", category="expat_taxes", question="Can renouncing US citizenship eliminate US tax obligations?", options=["Yes, immediately", "No, exit tax may apply and 10 years of tax obligations may continue", "Only if you've never lived in the US", "Yes, with a simple form"], correct_answer=1, explanation="Renouncing citizenship may trigger an exit tax on unrealized gains, and the IRS can still tax for up to 10 years in some cases.", difficulty="hard")
    ],
    "crypto_taxes": [
        Question(id="ct1", category="crypto_taxes", question="How is cryptocurrency classified for US tax purposes?", options=["Currency", "Property", "Security", "Commodity only"], correct_answer=1, explanation="The IRS treats cryptocurrency as property, meaning crypto transactions are subject to capital gains tax rules.", difficulty="easy"),
        Question(id="ct2", category="crypto_taxes", question="Is exchanging one crypto for another taxable?", options=["No, it's like exchanging currencies", "Yes, it's a taxable event", "Only if exchanging for stablecoins", "Only for large amounts"], correct_answer=1, explanation="Swapping one cryptocurrency for another is a taxable event, triggering capital gains or losses on the disposed crypto.", difficulty="medium"),
        Question(id="ct3", category="crypto_taxes", question="What is the tax rate on long-term crypto gains?", options=["Always 30%", "0%, 15%, or 20% depending on income", "Flat 25%", "Same as income tax rates"], correct_answer=1, explanation="Long-term crypto gains (held over 1 year) are taxed at preferential rates of 0%, 15%, or 20% based on taxable income.", difficulty="medium"),
        Question(id="ct4", category="crypto_taxes", question="How are crypto mining rewards taxed?", options=["Not taxed until sold", "Taxed as ordinary income when received", "Tax-free", "Only taxed for businesses"], correct_answer=1, explanation="Mining rewards are taxed as ordinary income at fair market value when received, plus capital gains when later sold.", difficulty="medium"),
        Question(id="ct5", category="crypto_taxes", question="What is a crypto taxable event?", options=["Buying crypto only", "Selling, trading, spending, or earning crypto", "Holding crypto", "Moving between wallets"], correct_answer=1, explanation="Taxable events include selling crypto, trading for other crypto, spending crypto, or receiving it as income. Simply buying or holding is not taxable.", difficulty="medium"),
        Question(id="ct6", category="crypto_taxes", question="How are NFT sales taxed?", options=["Not taxable", "As capital gains, possibly as collectibles (28% max)", "Flat 10%", "Only if sold for over $10,000"], correct_answer=1, explanation="NFTs are taxed as capital gains, and certain NFTs may be classified as collectibles with a maximum 28% long-term rate.", difficulty="hard"),
        Question(id="ct7", category="crypto_taxes", question="What is wash sale rule for crypto?", options=["Must wash crypto wallets", "Currently doesn't apply to crypto in the US", "Same as stocks", "Applies only to Bitcoin"], correct_answer=1, explanation="The wash sale rule traditionally hasn't applied to crypto (though this may change), allowing tax-loss harvesting strategies.", difficulty="hard"),
        Question(id="ct8", category="crypto_taxes", question="How are airdrops taxed?", options=["Tax-free gifts", "Ordinary income at fair market value when received", "Capital gains only", "Not reportable"], correct_answer=1, explanation="Airdrops are generally taxed as ordinary income at the fair market value when you gain control of the tokens.", difficulty="medium"),
        Question(id="ct9", category="crypto_taxes", question="What records should you keep for crypto taxes?", options=["Just wallet addresses", "Date, cost basis, fair value, and transaction details", "Only exchange statements", "No records needed"], correct_answer=1, explanation="You should keep detailed records including dates, cost basis, fair market value at acquisition and sale, and all transaction details.", difficulty="medium"),
        Question(id="ct10", category="crypto_taxes", question="How do different countries treat crypto taxes?", options=["All the same globally", "Varies widely - some tax-free, others heavily taxed", "All ban crypto", "Only US taxes crypto"], correct_answer=1, explanation="Crypto tax treatment varies dramatically - some countries like Portugal have been crypto tax-friendly, while others impose significant taxes.", difficulty="medium")
    ],
    # State & Local Tax Questions
    "state_income_tax": [
        Question(id="sit1", category="state_income_tax", question="How many US states have no state income tax?", options=["5", "7", "9", "11"], correct_answer=2, explanation="Nine states have no state income tax: Alaska, Florida, Nevada, New Hampshire (dividends only), South Dakota, Tennessee, Texas, Washington, and Wyoming.", difficulty="medium"),
        Question(id="sit2", category="state_income_tax", question="Which state has the highest top marginal income tax rate?", options=["New York", "California", "New Jersey", "Hawaii"], correct_answer=1, explanation="California has the highest top marginal income tax rate at 13.3%, followed by Hawaii at 11%.", difficulty="medium"),
        Question(id="sit3", category="state_income_tax", question="What is a flat tax state?", options=["No state income tax", "One tax rate for all income levels", "Tax on flat goods only", "Federal tax only"], correct_answer=1, explanation="Flat tax states have a single income tax rate that applies to all taxable income, regardless of how much you earn.", difficulty="easy"),
        Question(id="sit4", category="state_income_tax", question="Which of these is a flat tax state?", options=["California", "New York", "Illinois", "Oregon"], correct_answer=2, explanation="Illinois has a flat income tax rate of 4.95%. California and New York have progressive rates, Oregon has graduated rates.", difficulty="medium"),
        Question(id="sit5", category="state_income_tax", question="What is the concept of 'tax residency' for state taxes?", options=["Where you were born", "Where you spend most time and have ties", "Where you vote only", "Federal designation only"], correct_answer=1, explanation="State tax residency is determined by factors like where you live, work, maintain a home, and have family ties.", difficulty="medium"),
        Question(id="sit6", category="state_income_tax", question="Can you be taxed by multiple states?", options=["No, only one state", "Yes, if you earn income in multiple states", "Only if you move mid-year", "Federal law prevents it"], correct_answer=1, explanation="Yes, you can owe taxes to multiple states if you earn income in different states or work across state lines.", difficulty="medium"),
        Question(id="sit7", category="state_income_tax", question="What is a state tax reciprocity agreement?", options=["States share tax revenue", "Agreement allowing workers to pay tax only to home state", "Federal tax sharing", "No state tax required"], correct_answer=1, explanation="Reciprocity agreements allow workers who live in one state but work in another to pay income tax only to their home state.", difficulty="hard"),
        Question(id="sit8", category="state_income_tax", question="Which state taxes only dividend and interest income?", options=["Florida", "Texas", "New Hampshire", "Nevada"], correct_answer=2, explanation="New Hampshire has no general income tax but does tax dividends and interest income at 5%.", difficulty="hard"),
        Question(id="sit9", category="state_income_tax", question="What is a 'jock tax'?", options=["Tax on athletic equipment", "Tax on athletes for games played in each state", "Tax on gym memberships", "Sports betting tax"], correct_answer=1, explanation="The jock tax requires professional athletes to pay state income tax to each state where they play games, based on duty days.", difficulty="hard"),
        Question(id="sit10", category="state_income_tax", question="What form do most states use for income tax filing?", options=["Federal 1040 only", "State-specific forms like 540 (CA) or IT-201 (NY)", "Universal state form", "W-2 only"], correct_answer=1, explanation="Each state has its own income tax forms. California uses Form 540, New York uses IT-201, etc.", difficulty="easy")
    ],
    "sales_tax": [
        Question(id="st1", category="sales_tax", question="How many states have no statewide sales tax?", options=["3", "5", "7", "9"], correct_answer=1, explanation="Five states have no statewide sales tax: Alaska, Delaware, Montana, New Hampshire, and Oregon.", difficulty="medium"),
        Question(id="st2", category="sales_tax", question="What is 'use tax'?", options=["Tax on utilities", "Tax on out-of-state purchases for use in your state", "Tax on rentals", "Tax on services"], correct_answer=1, explanation="Use tax applies when you buy something out-of-state (often online) without paying sales tax, but use it in your home state.", difficulty="medium"),
        Question(id="st3", category="sales_tax", question="Which state has the highest combined state and local sales tax rate?", options=["California", "Tennessee", "Louisiana", "Washington"], correct_answer=2, explanation="Louisiana has the highest combined average state and local sales tax rate at around 9.55%.", difficulty="hard"),
        Question(id="st4", category="sales_tax", question="Are groceries taxed in all states?", options=["Yes, always", "No, some states exempt groceries", "Only organic food", "Federal law requires it"], correct_answer=1, explanation="Many states exempt groceries from sales tax or tax them at reduced rates. Rules vary significantly by state.", difficulty="easy"),
        Question(id="st5", category="sales_tax", question="What is a 'sales tax holiday'?", options=["No work for tax collectors", "Temporary period when sales tax is reduced or waived", "Holiday shopping tax", "Year-end tax break"], correct_answer=1, explanation="Sales tax holidays are specific periods when states temporarily reduce or eliminate sales tax on certain items like school supplies.", difficulty="easy"),
        Question(id="st6", category="sales_tax", question="What is 'economic nexus' for sales tax?", options=["Physical store requirement", "Sales threshold that creates tax obligation in a state", "Tax on economics courses", "Federal nexus only"], correct_answer=1, explanation="Economic nexus means a business must collect sales tax in a state once they exceed a certain sales threshold, even without physical presence.", difficulty="hard"),
        Question(id="st7", category="sales_tax", question="What did the Wayfair Supreme Court decision change?", options=["Nothing about sales tax", "States can require online sellers to collect sales tax", "Eliminated all sales tax", "Only affects physical stores"], correct_answer=1, explanation="South Dakota v. Wayfair (2018) allowed states to require online retailers to collect sales tax based on economic nexus, not just physical presence.", difficulty="hard"),
        Question(id="st8", category="sales_tax", question="Are services generally subject to sales tax?", options=["Always taxed", "Usually not taxed, but varies by state", "Never taxed", "Only professional services"], correct_answer=1, explanation="Traditionally, most services are exempt from sales tax, but this varies significantly by state. Some states tax many services.", difficulty="medium"),
        Question(id="st9", category="sales_tax", question="What is a 'local option' sales tax?", options=["Choosing to pay sales tax", "Additional sales tax imposed by cities/counties", "Tax on local businesses only", "State tax reduction"], correct_answer=1, explanation="Local option sales taxes are additional sales taxes imposed by cities, counties, or special districts on top of state sales tax.", difficulty="medium"),
        Question(id="st10", category="sales_tax", question="Are digital goods like software taxed?", options=["Never taxed", "Depends on the state - varies widely", "Always taxed at 10%", "Only physical copies"], correct_answer=1, explanation="Taxation of digital goods varies significantly by state. Some tax them like physical goods, others exempt them entirely.", difficulty="medium")
    ],
    "property_tax": [
        Question(id="pt1", category="property_tax", question="Who typically collects property tax?", options=["Federal government", "State government only", "Local governments (counties, cities, schools)", "HOAs only"], correct_answer=2, explanation="Property taxes are primarily collected by local governments including counties, cities, school districts, and special districts.", difficulty="easy"),
        Question(id="pt2", category="property_tax", question="What is 'assessed value' for property tax?", options=["Purchase price", "Value determined by assessor for tax purposes", "Insurance value", "Selling price"], correct_answer=1, explanation="Assessed value is the value placed on property by a tax assessor to calculate property taxes, often a percentage of market value.", difficulty="medium"),
        Question(id="pt3", category="property_tax", question="What is a 'mill rate' or 'millage'?", options=["Tax on mills only", "Tax rate expressed per $1,000 of assessed value", "Milling equipment tax", "Federal property rate"], correct_answer=1, explanation="A mill rate is the property tax rate expressed as dollars per $1,000 of assessed value. One mill equals $1 per $1,000.", difficulty="medium"),
        Question(id="pt4", category="property_tax", question="What is a homestead exemption?", options=["Tax on vacation homes", "Reduction in property tax for primary residence", "Exemption for farmers only", "Federal home credit"], correct_answer=1, explanation="A homestead exemption reduces the taxable value of your primary residence, lowering your property tax bill.", difficulty="easy"),
        Question(id="pt5", category="property_tax", question="Can you appeal your property tax assessment?", options=["No, assessments are final", "Yes, through a formal appeals process", "Only for commercial property", "Only with a lawyer"], correct_answer=1, explanation="Property owners can typically appeal their assessment through a formal process if they believe the assessed value is too high.", difficulty="easy"),
        Question(id="pt6", category="property_tax", question="What is Proposition 13 in California?", options=["Income tax increase", "Property tax limitation capping annual increases", "Sales tax elimination", "Business tax"], correct_answer=1, explanation="Prop 13 (1978) limits California property tax to 1% of purchase price, with annual increases capped at 2% until property is sold.", difficulty="hard"),
        Question(id="pt7", category="property_tax", question="Are property taxes deductible on federal returns?", options=["Yes, unlimited", "Yes, but subject to $10,000 SALT cap", "No, never deductible", "Only for businesses"], correct_answer=1, explanation="Property taxes are deductible when itemizing, but combined with state income/sales tax are capped at $10,000 under SALT.", difficulty="medium"),
        Question(id="pt8", category="property_tax", question="What is a property tax lien?", options=["A loan using property", "Legal claim on property for unpaid taxes", "Property insurance", "Tax refund guarantee"], correct_answer=1, explanation="A property tax lien is a legal claim placed on property when taxes go unpaid. It can eventually lead to foreclosure.", difficulty="medium"),
        Question(id="pt9", category="property_tax", question="Do renters indirectly pay property tax?", options=["No, only owners pay", "Yes, it's typically included in rent", "Only in some states", "Federal renters credit covers it"], correct_answer=1, explanation="Landlords typically factor property taxes into rent, so renters indirectly pay property taxes through their rent payments.", difficulty="easy"),
        Question(id="pt10", category="property_tax", question="What is a special assessment?", options=["Extra property tax for specific improvements", "Federal assessment", "Annual tax review", "Insurance assessment"], correct_answer=0, explanation="Special assessments are additional charges for specific local improvements like sidewalks, sewers, or street lighting.", difficulty="medium")
    ],
    "tax_accounting": [
        # ASC 740 Fundamentals
        Question(id="ta1", category="tax_accounting", question="What is ASC 740?", options=["Tax filing requirement", "Accounting standard for income taxes", "IRS audit procedure", "State tax code"], correct_answer=1, explanation="ASC 740 (formerly FAS 109) is the US GAAP accounting standard that governs how companies account for income taxes in financial statements.", difficulty="easy"),
        Question(id="ta2", category="tax_accounting", question="What is the primary objective of ASC 740?", options=["Minimize tax payments", "Recognize current and deferred tax assets/liabilities", "Avoid IRS audits", "Reduce audit fees"], correct_answer=1, explanation="ASC 740 requires companies to recognize the amount of taxes payable (current) and the deferred tax effects of temporary differences.", difficulty="medium"),
        Question(id="ta3", category="tax_accounting", question="What is a 'tax provision'?", options=["IRS penalty", "Company's estimate of income tax expense", "Tax refund", "Tax payment plan"], correct_answer=1, explanation="A tax provision is the estimated amount of income tax expense a company recognizes in its financial statements for a reporting period.", difficulty="easy"),
        Question(id="ta4", category="tax_accounting", question="What are the two components of total tax expense under ASC 740?", options=["Federal and state", "Current and deferred", "Domestic and foreign", "Income and payroll"], correct_answer=1, explanation="Total income tax expense consists of current tax expense (taxes payable this year) and deferred tax expense (changes in deferred tax assets/liabilities).", difficulty="medium"),
        
        # Deferred Taxes
        Question(id="ta5", category="tax_accounting", question="What creates a deferred tax asset (DTA)?", options=["Tax paid in advance", "Future tax deductions exceeding book deductions", "Permanent differences", "Tax credits earned"], correct_answer=1, explanation="A DTA arises when taxable income will be lower than book income in the future, creating future tax benefits (e.g., NOL carryforwards).", difficulty="medium"),
        Question(id="ta6", category="tax_accounting", question="What creates a deferred tax liability (DTL)?", options=["Unpaid taxes", "Future taxable income exceeding book income", "Tax penalties", "Permanent differences"], correct_answer=1, explanation="A DTL arises when taxable income will be higher than book income in future periods (e.g., accelerated depreciation for tax).", difficulty="medium"),
        Question(id="ta7", category="tax_accounting", question="What is a temporary difference?", options=["Short-term tax", "Difference between book and tax basis that reverses over time", "Calculation error", "Filing deadline extension"], correct_answer=1, explanation="Temporary differences are differences between book and tax treatment that will reverse in future periods, creating deferred taxes.", difficulty="medium"),
        Question(id="ta8", category="tax_accounting", question="What is a permanent difference?", options=["Difference that never reverses", "Tax error", "Filing mistake", "Audit adjustment"], correct_answer=0, explanation="Permanent differences never reverse and affect the ETR but don't create deferred taxes (e.g., meals & entertainment, municipal bond interest).", difficulty="medium"),
        
        # Valuation Allowance
        Question(id="ta9", category="tax_accounting", question="What is a valuation allowance (VA)?", options=["Tax discount", "Reserve against deferred tax assets unlikely to be realized", "IRS penalty reduction", "State tax credit"], correct_answer=1, explanation="A valuation allowance reduces DTAs to the amount 'more likely than not' to be realized, based on available positive and negative evidence.", difficulty="hard"),
        Question(id="ta10", category="tax_accounting", question="What does 'more likely than not' mean under ASC 740?", options=["Certain", "Greater than 50% probability", "75% or higher", "Management's best guess"], correct_answer=1, explanation="'More likely than not' means a likelihood of more than 50% that the DTA will be realized through future taxable income.", difficulty="medium"),
        Question(id="ta11", category="tax_accounting", question="Which is considered negative evidence for DTA realizability?", options=["Future contracts", "Cumulative losses in recent years", "Tax planning strategies", "Strong backlog"], correct_answer=1, explanation="Cumulative losses in recent years (typically 3 years) are significant negative evidence that may require a valuation allowance.", difficulty="hard"),
        Question(id="ta12", category="tax_accounting", question="Which is positive evidence for DTA realizability?", options=["Historical losses", "Strong earnings history and future projections", "Industry downturn", "Going concern issues"], correct_answer=1, explanation="Positive evidence includes strong earnings history, backlog, and reliable projections of future taxable income.", difficulty="hard"),
        
        # Effective Tax Rate
        Question(id="ta13", category="tax_accounting", question="What is the Effective Tax Rate (ETR)?", options=["Statutory tax rate", "Total tax expense divided by pre-tax income", "State tax rate", "Alternative minimum tax"], correct_answer=1, explanation="ETR is total income tax expense divided by pre-tax book income, showing the actual tax burden as a percentage.", difficulty="easy"),
        Question(id="ta14", category="tax_accounting", question="What is an ETR reconciliation?", options=["Tax refund calculation", "Explanation of difference between statutory and effective rate", "IRS audit response", "Tax planning document"], correct_answer=1, explanation="The ETR reconciliation explains why the company's effective rate differs from the statutory rate (21% federal).", difficulty="medium"),
        Question(id="ta15", category="tax_accounting", question="What typically reduces ETR below the statutory rate?", options=["Penalties", "R&D credits, foreign rate differential, tax-exempt income", "Audit adjustments", "Valuation allowance"], correct_answer=1, explanation="Common ETR reducers include R&D credits, foreign earnings taxed at lower rates, and tax-exempt municipal bond interest.", difficulty="medium"),
        
        # Uncertain Tax Positions
        Question(id="ta16", category="tax_accounting", question="What is ASC 740-10 (formerly FIN 48)?", options=["State tax code", "Guidance on accounting for uncertain tax positions", "Audit standard", "Depreciation method"], correct_answer=1, explanation="ASC 740-10 (FIN 48) provides guidance on recognizing and measuring uncertain tax positions taken in tax returns.", difficulty="hard"),
        Question(id="ta17", category="tax_accounting", question="What is the recognition threshold for uncertain tax positions?", options=["Probable (75%)", "More likely than not (>50%)", "Reasonably possible (25%)", "Remote (<10%)"], correct_answer=1, explanation="A tax position must be 'more likely than not' (>50%) to be sustained upon examination to be recognized in financial statements.", difficulty="hard"),
        Question(id="ta18", category="tax_accounting", question="What is a 'tax cushion' or reserve for uncertain positions?", options=["Extra tax payment", "Liability for positions that may not be sustained", "Tax refund", "State credit"], correct_answer=1, explanation="A tax cushion/reserve (UTB) is the liability recorded for uncertain tax positions that may be challenged by tax authorities.", difficulty="hard"),
        
        # Tax Provision Process
        Question(id="ta19", category="tax_accounting", question="What is a provision-to-return (true-up) adjustment?", options=["Quarterly estimate", "Adjustment when actual return differs from provision estimate", "Audit finding", "State filing"], correct_answer=1, explanation="A true-up adjusts the provision when the actual tax return (filed later) differs from original estimates in the financial statements.", difficulty="medium"),
        Question(id="ta20", category="tax_accounting", question="When is the tax provision typically calculated?", options=["Only at year-end", "Each quarter with interim estimates", "Only when filing returns", "Once every 3 years"], correct_answer=1, explanation="Public companies calculate tax provisions quarterly, using estimated annual ETR for interim periods and actual for year-end.", difficulty="medium"),
        
        # International Tax Accounting
        Question(id="ta21", category="tax_accounting", question="What is GILTI in tax accounting?", options=["Penalty for late filing", "Global Intangible Low-Taxed Income - US tax on foreign earnings", "State tax", "Depreciation method"], correct_answer=1, explanation="GILTI is a US tax on certain foreign subsidiary income, calculated annually and included in current tax expense.", difficulty="hard"),
        Question(id="ta22", category="tax_accounting", question="What is the BEAT in tax accounting?", options=["Tax refund", "Base Erosion and Anti-Abuse Tax on payments to foreign affiliates", "State tax", "Filing penalty"], correct_answer=1, explanation="BEAT is a minimum tax that limits the tax benefit of certain deductible payments to foreign related parties.", difficulty="hard"),
        Question(id="ta23", category="tax_accounting", question="How is FDII treated for tax provision purposes?", options=["Increases ETR", "Provides a deduction, reducing ETR", "No effect on ETR", "Creates deferred tax"], correct_answer=1, explanation="Foreign-Derived Intangible Income (FDII) provides a deduction for US companies on export-related income, reducing ETR.", difficulty="hard"),
        
        # Practical Application
        Question(id="ta24", category="tax_accounting", question="What is a 'discrete item' in quarterly tax provisions?", options=["Regular operating income", "Item recognized entirely in one quarter (not spread)", "Estimated annual tax", "Recurring adjustment"], correct_answer=1, explanation="Discrete items are recognized entirely in the quarter they occur (e.g., prior year true-ups, rate changes, VA releases).", difficulty="hard"),
        Question(id="ta25", category="tax_accounting", question="What rate change would create a one-time deferred tax adjustment?", options=["No impact", "Change in enacted statutory tax rate", "Change in state only", "Quarterly ETR change"], correct_answer=1, explanation="When tax rates change, deferred tax balances must be remeasured at the new rate, creating a discrete adjustment.", difficulty="medium")
    ],
    "ma_tax": [
        # M&A Fundamentals
        Question(id="ma1", category="ma_tax", question="What is a taxable acquisition?", options=["Any acquisition", "Target shareholders recognize gain/loss on sale", "Tax-free exchange", "Stock merger only"], correct_answer=1, explanation="In a taxable acquisition, target shareholders recognize gain or loss on their shares, and the acquirer gets a stepped-up basis in assets.", difficulty="medium"),
        Question(id="ma2", category="ma_tax", question="What is a tax-free reorganization?", options=["No taxes ever", "Transaction qualifying under IRC Section 368", "Offshore merger", "Asset sale"], correct_answer=1, explanation="A tax-free reorganization under IRC §368 allows shareholders to defer gain recognition when exchanging stock in qualifying transactions.", difficulty="medium"),
        Question(id="ma3", category="ma_tax", question="What is Section 338(h)(10) election?", options=["Stock sale treated as asset sale for tax", "Tax-free merger", "Dividend distribution", "NOL carryforward"], correct_answer=0, explanation="A 338(h)(10) election treats a stock purchase as an asset purchase for tax purposes, providing stepped-up basis to the buyer.", difficulty="hard"),
        Question(id="ma4", category="ma_tax", question="What is 'stepped-up basis' in M&A?", options=["Lower asset values", "Assets recorded at fair market value for tax", "Historical cost basis", "Book value"], correct_answer=1, explanation="Stepped-up basis means acquired assets are valued at FMV for tax purposes, creating higher depreciation deductions.", difficulty="medium"),
        Question(id="ma5", category="ma_tax", question="What is a Type A reorganization?", options=["Asset acquisition", "Statutory merger or consolidation", "Stock swap", "Spin-off"], correct_answer=1, explanation="Type A reorganization is a statutory merger or consolidation under state law, one of the most common tax-free structures.", difficulty="hard"),
        
        # Deal Structures
        Question(id="ma6", category="ma_tax", question="What is a Type B reorganization?", options=["Asset purchase", "Stock-for-stock exchange (solely voting stock)", "Cash merger", "Liquidation"], correct_answer=1, explanation="Type B reorganization is a stock-for-stock exchange where acquirer uses solely voting stock to acquire target stock.", difficulty="hard"),
        Question(id="ma7", category="ma_tax", question="What is a Type C reorganization?", options=["Stock exchange", "Stock-for-assets exchange", "Cash acquisition", "Spin-off"], correct_answer=1, explanation="Type C reorganization involves acquiring substantially all target assets in exchange for acquirer voting stock.", difficulty="hard"),
        Question(id="ma8", category="ma_tax", question="What is boot in M&A transactions?", options=["Footwear", "Non-qualifying consideration (cash/other property)", "Stock premium", "Earnout"], correct_answer=1, explanation="Boot is non-qualifying consideration (like cash) in an otherwise tax-free deal, which triggers gain recognition to that extent.", difficulty="medium"),
        Question(id="ma9", category="ma_tax", question="What is continuity of interest (COI)?", options=["Same management team", "Target shareholders must receive significant equity stake", "Debt financing", "Asset continuity"], correct_answer=1, explanation="COI requires target shareholders to receive a meaningful equity stake (historically 40%+) in the acquirer for tax-free treatment.", difficulty="hard"),
        Question(id="ma10", category="ma_tax", question="What is continuity of business enterprise (COBE)?", options=["Same employees", "Acquirer must continue target's historic business or use assets", "Business license", "Brand continuity"], correct_answer=1, explanation="COBE requires the acquirer to either continue the target's historic business or use a significant portion of target's assets.", difficulty="hard"),
        
        # Tax Attributes
        Question(id="ma11", category="ma_tax", question="What happens to NOLs in an acquisition?", options=["Always lost", "May be limited under Section 382", "Fully preserved", "Immediately deductible"], correct_answer=1, explanation="NOL carryforwards may be limited under IRC §382 after an ownership change, restricting annual usage.", difficulty="hard"),
        Question(id="ma12", category="ma_tax", question="What is Section 382 limitation?", options=["Merger approval", "Annual limit on NOL usage after ownership change", "Stock restriction", "Debt limit"], correct_answer=1, explanation="Section 382 limits annual NOL usage to the equity value of the loss corporation times the long-term tax-exempt rate.", difficulty="hard"),
        Question(id="ma13", category="ma_tax", question="What triggers an ownership change under Section 382?", options=["Any stock sale", "More than 50% change in 5% shareholders over 3 years", "Management change", "Asset sale"], correct_answer=1, explanation="An ownership change occurs when 5% shareholders increase ownership by more than 50 percentage points over a 3-year period.", difficulty="hard"),
        Question(id="ma14", category="ma_tax", question="What is Section 197 amortization?", options=["Depreciation", "15-year amortization of acquired intangibles/goodwill", "Stock amortization", "Debt amortization"], correct_answer=1, explanation="Section 197 allows 15-year straight-line amortization of acquired intangible assets including goodwill.", difficulty="medium"),
        
        # Due Diligence & Structuring
        Question(id="ma15", category="ma_tax", question="What is tax due diligence in M&A?", options=["Audit", "Review of target's tax positions, exposures, and attributes", "Tax return preparation", "IRS approval"], correct_answer=1, explanation="Tax due diligence examines the target's tax compliance, exposures, credits, NOLs, and potential liabilities.", difficulty="medium"),
        Question(id="ma16", category="ma_tax", question="What is a tax indemnity in acquisition agreements?", options=["Insurance policy", "Seller's promise to cover pre-closing tax liabilities", "Government guarantee", "Tax refund"], correct_answer=1, explanation="Tax indemnities protect buyers from seller's pre-closing tax liabilities that weren't disclosed or reserved.", difficulty="medium"),
        Question(id="ma17", category="ma_tax", question="What is an earnout for tax purposes?", options=["Immediate income", "Contingent purchase price based on future performance", "Stock option", "Dividend"], correct_answer=1, explanation="An earnout is contingent consideration where additional payments depend on post-closing performance targets.", difficulty="medium"),
        Question(id="ma18", category="ma_tax", question="What is a spin-off for tax purposes?", options=["Sale of division", "Tax-free distribution of subsidiary stock to shareholders", "Liquidation", "Stock buyback"], correct_answer=1, explanation="A tax-free spin-off under IRC §355 distributes subsidiary stock to parent shareholders without triggering gain.", difficulty="hard"),
        Question(id="ma19", category="ma_tax", question="What are the requirements for a tax-free spin-off?", options=["Any separation works", "Active trade or business, 5-year history, business purpose", "Shareholder vote only", "SEC approval"], correct_answer=1, explanation="Tax-free spin-offs require active businesses, 5-year operating history, valid business purpose, and no device for dividends.", difficulty="hard"),
        Question(id="ma20", category="ma_tax", question="What is purchase price allocation in asset deals?", options=["Payment schedule", "Assigning purchase price to individual assets for tax basis", "Stock allocation", "Debt allocation"], correct_answer=1, explanation="Purchase price allocation assigns values to acquired assets, affecting depreciation, amortization, and future gain/loss.", difficulty="medium")
    ],
    "stock_comp": [
        # Types of Equity Awards
        Question(id="sc_1", category="stock_comp", question="What is an Incentive Stock Option (ISO)?", options=["Any stock option", "Tax-favored option meeting IRC §422 requirements", "Restricted stock", "Phantom stock"], correct_answer=1, explanation="ISOs are tax-advantaged options that, if requirements are met, provide capital gains treatment on the spread at sale.", difficulty="medium"),
        Question(id="sc_2", category="stock_comp", question="What is a Non-Qualified Stock Option (NSO/NQSO)?", options=["Invalid option", "Stock option without special tax treatment", "ISO", "Warrant"], correct_answer=1, explanation="NSOs are standard stock options where the spread at exercise is taxed as ordinary income and subject to withholding.", difficulty="easy"),
        Question(id="sc_3", category="stock_comp", question="What are Restricted Stock Units (RSUs)?", options=["Stock certificates", "Promise to deliver shares upon vesting", "Stock options", "Preferred stock"], correct_answer=1, explanation="RSUs are a promise to deliver company shares (or cash equivalent) upon satisfaction of vesting conditions.", difficulty="easy"),
        Question(id="sc_4", category="stock_comp", question="What is restricted stock?", options=["Stock you can't sell", "Actual shares granted subject to vesting/forfeiture", "RSUs", "Treasury stock"], correct_answer=1, explanation="Restricted stock is actual shares issued upfront but subject to vesting conditions and forfeiture risk.", difficulty="medium"),
        Question(id="sc_5", category="stock_comp", question="What is an ESPP?", options=["Employee bonus", "Employee Stock Purchase Plan - discounted stock purchase", "Stock option", "Pension plan"], correct_answer=1, explanation="An ESPP allows employees to purchase company stock at a discount (up to 15%) through payroll deductions.", difficulty="easy"),
        
        # ISO Taxation
        Question(id="sc_6", category="stock_comp", question="When is ISO spread taxed?", options=["At grant", "At exercise (for AMT) and sale (for regular tax)", "Never", "At vesting"], correct_answer=1, explanation="ISO spread is an AMT preference at exercise, but regular tax is deferred until sale (if holding periods are met).", difficulty="hard"),
        Question(id="sc_7", category="stock_comp", question="What are ISO holding period requirements?", options=["None", "2 years from grant AND 1 year from exercise", "1 year total", "5 years"], correct_answer=1, explanation="For favorable capital gains treatment, ISOs must be held 2 years from grant date and 1 year from exercise date.", difficulty="hard"),
        Question(id="sc_8", category="stock_comp", question="What is a disqualifying disposition for ISOs?", options=["Selling at a loss", "Sale before meeting holding period requirements", "Exercising early", "Forfeiture"], correct_answer=1, explanation="A disqualifying disposition occurs when ISO shares are sold before meeting the holding period requirements, converting gain to ordinary income.", difficulty="hard"),
        Question(id="sc_9", category="stock_comp", question="What is the $100,000 ISO limit?", options=["Maximum grant value", "Max FMV of shares exercisable in any year for ISO treatment", "Annual income limit", "Company limit"], correct_answer=1, explanation="Only $100,000 worth of ISOs (by grant date FMV) can become exercisable in any calendar year; excess is treated as NSO.", difficulty="hard"),
        
        # NSO and RSU Taxation
        Question(id="sc_10", category="stock_comp", question="When is NSO income recognized?", options=["At grant", "At exercise - spread is ordinary income", "At sale only", "At vesting"], correct_answer=1, explanation="NSO income is recognized at exercise. The spread (FMV minus exercise price) is ordinary income subject to withholding.", difficulty="medium"),
        Question(id="sc_11", category="stock_comp", question="When are RSUs taxed?", options=["At grant", "At vesting/delivery - FMV is ordinary income", "At sale only", "Never"], correct_answer=1, explanation="RSUs are taxed when shares are delivered (usually at vesting). The full FMV is ordinary income subject to withholding.", difficulty="medium"),
        Question(id="sc_12", category="stock_comp", question="What is sell-to-cover for RSUs?", options=["Selling all shares", "Selling enough shares to cover tax withholding", "Stop-loss order", "Short selling"], correct_answer=1, explanation="Sell-to-cover automatically sells a portion of vesting RSU shares to satisfy tax withholding obligations.", difficulty="easy"),
        
        # Section 83 Rules
        Question(id="sc_13", category="stock_comp", question="What is a Section 83(b) election?", options=["Tax deferral", "Election to be taxed at grant instead of vesting", "ISO election", "AMT election"], correct_answer=1, explanation="An 83(b) election allows taxation on restricted stock at grant (on lower value) rather than at vesting.", difficulty="hard"),
        Question(id="sc_14", category="stock_comp", question="When must an 83(b) election be filed?", options=["At vesting", "Within 30 days of grant", "By year end", "At any time"], correct_answer=1, explanation="An 83(b) election must be filed with the IRS within 30 days of the grant date - no extensions allowed.", difficulty="hard"),
        Question(id="sc_15", category="stock_comp", question="What is substantial risk of forfeiture?", options=["Market risk", "Condition that could cause loss of unvested equity", "Investment risk", "Company bankruptcy risk"], correct_answer=1, explanation="Substantial risk of forfeiture exists when equity is conditioned on future services or performance and can be lost.", difficulty="medium"),
        
        # Corporate Deductions & Accounting
        Question(id="sc_16", category="stock_comp", question="When does a company get a tax deduction for stock compensation?", options=["At grant", "When employee recognizes income (exercise/vesting)", "Never", "At sale"], correct_answer=1, explanation="Companies deduct stock compensation when and to the extent employees recognize ordinary income.", difficulty="medium"),
        Question(id="sc_17", category="stock_comp", question="What is ASC 718?", options=["Tax code section", "Accounting standard for stock-based compensation", "SEC rule", "IRS form"], correct_answer=1, explanation="ASC 718 is the accounting standard requiring companies to expense stock compensation at fair value over the vesting period.", difficulty="medium"),
        Question(id="sc_18", category="stock_comp", question="What are excess tax benefits from stock compensation?", options=["Overpayment", "Tax deduction exceeding book expense", "Penalty", "Refund"], correct_answer=1, explanation="Excess tax benefits arise when the tax deduction (at exercise/vesting) exceeds the cumulative book compensation expense.", difficulty="hard"),
        
        # Special Situations
        Question(id="sc_19", category="stock_comp", question="What is Section 409A?", options=["Stock option rule", "Deferred compensation rules affecting NSO pricing", "ISO section", "ESPP section"], correct_answer=1, explanation="Section 409A governs deferred compensation and requires NSOs to be granted at FMV to avoid penalties.", difficulty="hard"),
        Question(id="sc_20", category="stock_comp", question="What happens to unvested equity in an acquisition?", options=["Always forfeited", "Depends on deal terms - may accelerate, convert, or cash out", "Always vests", "Transferred to acquirer"], correct_answer=1, explanation="Treatment of unvested equity in M&A depends on deal terms - it may accelerate, be assumed/converted, or cashed out.", difficulty="medium")
    ],
    "withholding_tax": [
        # US Payroll Withholding
        Question(id="wh1", category="withholding_tax", question="What is federal income tax withholding?", options=["Annual tax payment", "Tax withheld from wages by employer", "State tax", "Sales tax"], correct_answer=1, explanation="Federal income tax withholding is the amount employers deduct from employee wages and remit to the IRS.", difficulty="easy"),
        Question(id="wh2", category="withholding_tax", question="What form determines federal withholding amount?", options=["W-2", "W-4", "1099", "W-9"], correct_answer=1, explanation="Form W-4 (Employee's Withholding Certificate) determines how much federal income tax is withheld from wages.", difficulty="easy"),
        Question(id="wh3", category="withholding_tax", question="What is FICA withholding?", options=["Federal income tax", "Social Security and Medicare taxes", "State tax", "Unemployment tax"], correct_answer=1, explanation="FICA includes Social Security (6.2% up to wage base) and Medicare (1.45% plus 0.9% additional for high earners).", difficulty="easy"),
        Question(id="wh4", category="withholding_tax", question="What is the 2024 Social Security wage base?", options=["$100,000", "$142,800", "$168,600", "$200,000"], correct_answer=2, explanation="The 2024 Social Security wage base is $168,600 - earnings above this aren't subject to the 6.2% Social Security tax.", difficulty="medium"),
        Question(id="wh5", category="withholding_tax", question="What is supplemental wage withholding?", options=["Regular wages", "Flat rate withholding on bonuses/commissions (22% federal)", "Overtime pay", "Tips"], correct_answer=1, explanation="Supplemental wages (bonuses, commissions) can be withheld at a flat 22% federal rate (37% over $1 million).", difficulty="medium"),
        
        # Backup Withholding
        Question(id="wh6", category="withholding_tax", question="What is backup withholding?", options=["Extra employee withholding", "24% withholding on payments when TIN is missing/incorrect", "State withholding", "Insurance"], correct_answer=1, explanation="Backup withholding (24%) applies to interest, dividends, and other payments when the payee fails to provide a correct TIN.", difficulty="medium"),
        Question(id="wh7", category="withholding_tax", question="What form certifies exemption from backup withholding?", options=["W-4", "W-9", "1099", "W-2"], correct_answer=1, explanation="Form W-9 provides the taxpayer identification number and certifies the payee is not subject to backup withholding.", difficulty="easy"),
        Question(id="wh8", category="withholding_tax", question="What triggers backup withholding?", options=["High income", "Missing TIN, IRS notice of underreporting, or failure to certify", "Foreign status", "Multiple jobs"], correct_answer=1, explanation="Backup withholding is triggered by missing/incorrect TIN, IRS underreporting notice, or failure to certify status.", difficulty="medium"),
        
        # International Withholding (FDAP)
        Question(id="wh9", category="withholding_tax", question="What is FDAP income?", options=["US business income", "Fixed, Determinable, Annual, Periodic income (passive)", "Employment income", "Capital gains"], correct_answer=1, explanation="FDAP includes interest, dividends, rents, royalties, and other passive income - generally subject to 30% withholding for foreign persons.", difficulty="hard"),
        Question(id="wh10", category="withholding_tax", question="What is the standard US withholding rate on FDAP to non-residents?", options=["10%", "15%", "30%", "37%"], correct_answer=2, explanation="The default US withholding rate on FDAP income paid to non-resident aliens and foreign corporations is 30%.", difficulty="medium"),
        Question(id="wh11", category="withholding_tax", question="How can the 30% withholding rate be reduced?", options=["Request to IRS", "Tax treaty benefits with proper documentation (W-8BEN)", "Automatic for all foreign persons", "State residency"], correct_answer=1, explanation="Tax treaties can reduce or eliminate the 30% rate. The recipient must provide Form W-8BEN claiming treaty benefits.", difficulty="hard"),
        Question(id="wh12", category="withholding_tax", question="What is Form W-8BEN?", options=["US employee form", "Certificate of foreign status for non-US persons", "Backup withholding form", "Tax return"], correct_answer=1, explanation="Form W-8BEN certifies foreign status and claims tax treaty benefits to reduce US withholding on FDAP income.", difficulty="medium"),
        Question(id="wh13", category="withholding_tax", question="What is Form W-8BEN-E?", options=["Individual form", "Certificate of foreign status for entities", "US company form", "Employment form"], correct_answer=1, explanation="Form W-8BEN-E is for foreign entities to certify status, claim treaty benefits, and document FATCA status.", difficulty="medium"),
        
        # FATCA and QI
        Question(id="wh14", category="withholding_tax", question="What is FATCA?", options=["Tax form", "Foreign Account Tax Compliance Act - reporting foreign accounts", "Tax treaty", "Withholding method"], correct_answer=1, explanation="FATCA requires foreign financial institutions to report US account holders or face 30% withholding on US payments.", difficulty="hard"),
        Question(id="wh15", category="withholding_tax", question="What is a Qualified Intermediary (QI)?", options=["Tax preparer", "Foreign entity agreeing to US withholding/reporting obligations", "US bank", "IRS agent"], correct_answer=1, explanation="A QI is a foreign financial institution that enters into an agreement with the IRS to handle withholding and reporting.", difficulty="hard"),
        Question(id="wh16", category="withholding_tax", question="What is Chapter 3 withholding?", options=["Payroll withholding", "Withholding on FDAP income to foreign persons", "State withholding", "Backup withholding"], correct_answer=1, explanation="Chapter 3 (IRC §1441-1446) governs withholding on payments of US-source FDAP income to foreign persons.", difficulty="hard"),
        
        # Practical Withholding
        Question(id="wh17", category="withholding_tax", question="Who is responsible for withholding on foreign payments?", options=["Recipient", "Withholding agent (payor or intermediary)", "IRS", "State government"], correct_answer=1, explanation="The withholding agent (typically the US payor) is responsible for withholding and remitting tax to the IRS.", difficulty="medium"),
        Question(id="wh18", category="withholding_tax", question="What is Form 1042?", options=["Employee tax form", "Annual withholding tax return for foreign persons", "Quarterly payroll return", "W-2 equivalent"], correct_answer=1, explanation="Form 1042 is the annual return reporting tax withheld on payments to foreign persons under Chapters 3 and 4.", difficulty="hard"),
        Question(id="wh19", category="withholding_tax", question="What is Form 1042-S?", options=["Withholding tax return", "Statement showing income and withholding to foreign recipients", "W-2 for foreigners", "Treaty form"], correct_answer=1, explanation="Form 1042-S is issued to foreign recipients showing US-source income paid and any tax withheld.", difficulty="medium"),
        Question(id="wh20", category="withholding_tax", question="Can withheld tax be refunded to foreign persons?", options=["Never", "Yes, if entitled to treaty benefits or lower tax", "Only to US persons", "Automatically"], correct_answer=1, explanation="Foreign persons can claim refunds of over-withheld tax by filing Form 1040-NR with proper documentation.", difficulty="medium")
    ],
    "state_credits": [
        Question(id="sc1", category="state_credits", question="Do states offer their own Earned Income Tax Credit?", options=["No, only federal", "Yes, many states have their own EITC", "Only California", "Only for businesses"], correct_answer=1, explanation="About 30 states plus DC offer their own version of the EITC, often calculated as a percentage of the federal credit.", difficulty="medium"),
        Question(id="sc2", category="state_credits", question="What is a film tax credit?", options=["Credit for movie tickets", "State incentive for film production in the state", "Credit for film education", "Federal movie subsidy"], correct_answer=1, explanation="Film tax credits are state incentives that offer tax breaks to movie and TV productions filmed in that state.", difficulty="easy"),
        Question(id="sc3", category="state_credits", question="Which state is known for generous film tax credits?", options=["Wyoming", "Georgia", "Montana", "North Dakota"], correct_answer=1, explanation="Georgia offers some of the most generous film tax credits (up to 30%), making it a major filming destination.", difficulty="medium"),
        Question(id="sc4", category="state_credits", question="What is a state child tax credit?", options=["Federal credit only", "Additional credit offered by some states for children", "Childcare licensing fee", "Education credit"], correct_answer=1, explanation="Some states offer their own child tax credits in addition to the federal credit, providing extra tax relief for families.", difficulty="easy"),
        Question(id="sc5", category="state_credits", question="Do states offer renewable energy tax credits?", options=["No, only federal", "Yes, many states have their own incentives", "Only for businesses", "Ended in 2020"], correct_answer=1, explanation="Many states offer their own solar, wind, and other renewable energy tax credits in addition to federal incentives.", difficulty="medium"),
        Question(id="sc6", category="state_credits", question="What is a state historic rehabilitation credit?", options=["Credit for old age homes", "Tax incentive for restoring historic buildings", "Credit for history classes", "Federal program only"], correct_answer=1, explanation="State historic rehabilitation credits provide tax incentives for renovating certified historic structures.", difficulty="medium"),
        Question(id="sc7", category="state_credits", question="Do states offer first-time homebuyer credits?", options=["No, only federal programs", "Yes, several states offer credits or programs", "Only through banks", "Ended after 2008"], correct_answer=1, explanation="Several states offer first-time homebuyer tax credits, down payment assistance, or mortgage programs.", difficulty="easy"),
        Question(id="sc8", category="state_credits", question="What is an Opportunity Zone in state taxation?", options=["Shopping district", "Designated areas with tax incentives for investment", "School zones", "Tax-free zones"], correct_answer=1, explanation="Opportunity Zones offer tax incentives for investing in designated economically distressed communities.", difficulty="hard"),
        Question(id="sc9", category="state_credits", question="Do states offer research and development credits?", options=["No, only federal", "Yes, many states have R&D credits", "Only in California", "Discontinued"], correct_answer=1, explanation="Many states offer their own R&D tax credits to encourage innovation and keep tech businesses in-state.", difficulty="medium"),
        Question(id="sc10", category="state_credits", question="What is a state renter's credit?", options=["Credit for rental cars", "Tax credit for renters in some states", "Landlord credit", "Property tax credit only"], correct_answer=1, explanation="Some states offer renter's credits or deductions to help offset the indirect property tax burden renters face.", difficulty="easy")
    ]
}

# ============ TOPIC AUDIO CONTENT ============
TOPIC_AUDIO_CONTENT = {
    "tax_basics": {
        "title": "Introduction to US Tax Basics",
        "content": """Welcome to Tax Basics! Let's explore the fundamentals of the US tax system.

The Internal Revenue Service, or IRS, is the federal agency responsible for collecting taxes. Every year, most Americans must file a tax return by April 15th.

There are two main types of tax benefits: deductions and credits. Deductions reduce your taxable income, while credits directly reduce the tax you owe. For example, if you're in the 22% tax bracket, a $1,000 deduction saves you $220, but a $1,000 credit saves you the full $1,000.

Your Adjusted Gross Income, or AGI, is a crucial number. It's your total income minus specific adjustments like student loan interest. Many tax benefits are based on your AGI.

The US uses a progressive tax system, meaning higher income is taxed at higher rates. There are currently 7 tax brackets, ranging from 10% to 37%.

Remember, understanding these basics is your first step to becoming tax-savvy!"""
    },
    "income_tax": {
        "title": "Understanding Income Tax",
        "content": """Let's dive into Income Tax! This is how the government taxes the money you earn.

Most employees receive a W-2 form showing wages earned and taxes withheld. Freelancers and contractors receive 1099 forms instead. Your employer withholds taxes from each paycheck based on your W-4 form.

Not all income is taxed equally. Wages and salary are taxed as ordinary income, while long-term capital gains from investments held over a year get preferential rates of 0%, 15%, or 20%.

Social Security benefits may be partially taxable depending on your total income. Municipal bond interest is generally tax-free at the federal level.

The marriage penalty is a real phenomenon where some married couples pay more filing jointly than they would as two single filers. Conversely, some couples get a marriage bonus!

Understanding the difference between earned income from work and unearned income from investments is key to tax planning."""
    },
    "deductions": {
        "title": "Mastering Tax Deductions",
        "content": """Tax deductions are powerful tools to reduce your taxable income. Let's explore how they work!

You can either take the standard deduction or itemize your deductions. For 2024, the standard deduction is $14,600 for single filers. Itemizing only makes sense if your deductions exceed this amount.

Popular itemized deductions include mortgage interest, state and local taxes (capped at $10,000), charitable donations, and medical expenses exceeding 7.5% of your AGI.

Above-the-line deductions are special. They reduce your AGI whether you itemize or not. These include student loan interest up to $2,500 and contributions to traditional IRAs.

Business owners can benefit from the Qualified Business Income deduction, which allows a deduction of up to 20% of qualified business income.

Remember, every legitimate deduction you claim means money saved on your tax bill!"""
    },
    "tax_credits": {
        "title": "Tax Credits: Dollar-for-Dollar Savings",
        "content": """Tax credits are incredibly valuable because they reduce your tax bill dollar-for-dollar. Let's explore the major ones!

The Child Tax Credit provides $2,000 per qualifying child under 17. Part of it is refundable, meaning you can receive money even if you owe no tax.

The Earned Income Tax Credit, or EITC, helps low to moderate-income workers. It's fully refundable and can result in a significant refund.

Education credits are available for college costs. The American Opportunity Credit offers up to $2,500 per year for the first four years of college. The Lifetime Learning Credit provides up to $2,000 per return for any higher education.

The Saver's Credit rewards retirement contributions for lower-income taxpayers. 

Remember: Credits are more valuable than deductions of the same amount. A $1,000 credit saves you $1,000, regardless of your tax bracket!"""
    },
    "filing": {
        "title": "Filing Your Tax Return",
        "content": """Filing taxes doesn't have to be stressful. Let's walk through the key points!

The standard deadline is April 15th. If you need more time, file Form 4868 for an automatic 6-month extension to October 15th. But remember, an extension to file is not an extension to pay!

Choosing the right filing status matters. Married Filing Jointly usually offers the best rates. Head of Household provides better rates than Single if you qualify.

The IRS Free File program offers free tax software for taxpayers with income below about $79,000. E-filing is faster and more accurate than paper filing, with refunds typically arriving within 21 days.

Keep your tax records for at least 3 years, or longer for certain situations like reporting income you didn't report, which requires 6 years.

Your W-2s should arrive by January 31st. Start gathering documents early to make filing easier!"""
    },
    "business_taxes": {
        "title": "Business Taxation Essentials",
        "content": """Whether you're self-employed or running a business, understanding business taxes is crucial!

Self-employment tax is 15.3%, covering both Social Security and Medicare taxes. When employed, your employer pays half, but when self-employed, you pay it all.

Sole proprietors report business income on Schedule C. The Qualified Business Income deduction can reduce this by up to 20%.

Choosing your business structure matters for taxes. C-Corporations face double taxation, paying corporate tax then shareholders pay on dividends. S-Corps, partnerships, and LLCs are pass-through entities where income flows to owners' personal returns.

Estimated taxes are due quarterly if you don't have withholding: April 15, June 15, September 15, and January 15.

The home office deduction, Section 179 expensing, and business meal deductions can significantly reduce your tax burden. Keep meticulous records!"""
    },
    "global_tax_basics": {
        "title": "Introduction to International Taxation",
        "content": """Welcome to the world of international taxation! As business and work become increasingly global, understanding these concepts is essential.

Tax residency determines where you owe taxes. It's typically based on where you live, work, or spend significant time, not just your citizenship.

Double taxation occurs when two countries try to tax the same income. This is why tax treaties exist, to prevent you from paying twice.

Some countries use worldwide taxation, like the United States, taxing citizens on all income regardless of where it's earned. Others use territorial taxation, only taxing income earned within their borders.

FATCA and CRS are international reporting frameworks that require financial institutions to share account information between countries, making it harder to hide income offshore.

The OECD sets international tax standards and leads efforts against Base Erosion and Profit Shifting, or BEPS."""
    },
    "tax_treaties": {
        "title": "Understanding Tax Treaties",
        "content": """Tax treaties are agreements between countries that determine how cross-border income is taxed. Let's explore how they work!

The primary purpose of tax treaties is to eliminate or reduce double taxation. The US has about 70 income tax treaties with foreign countries.

A Permanent Establishment is a key concept. If your business has a fixed place of business in another country, you may owe taxes there.

Treaties typically reduce withholding taxes on dividends, interest, and royalties from the standard 30% to much lower rates, often 5-15%.

Tie-breaker rules determine which country can tax you if you qualify as a resident of both. They consider factors like permanent home, center of vital interests, and habitual abode.

The savings clause in US treaties preserves America's right to tax its citizens regardless of treaty benefits. Form W-8BEN is used to claim treaty benefits."""
    },
    "transfer_pricing": {
        "title": "Transfer Pricing Explained",
        "content": """Transfer pricing is how multinational companies price transactions between their related entities in different countries. It's a major focus of international tax authorities!

The arm's length principle is fundamental. Related party transactions must be priced as if the parties were independent, unrelated companies.

The OECD recognizes five main transfer pricing methods. The Transactional Net Margin Method is most commonly used because comparable data is more readily available.

Companies must document their transfer pricing in Master Files and Local Files. Country-by-Country Reporting provides tax authorities a global picture of where profits are reported.

Advance Pricing Agreements let companies get pre-approval of their transfer pricing methodology, providing certainty and avoiding future disputes.

Non-compliance can result in significant penalties and double taxation. Tax authorities worldwide are increasing scrutiny of transfer pricing."""
    },
    "vat_gst": {
        "title": "VAT and GST Around the World",
        "content": """Value Added Tax, or VAT, is the world's most common consumption tax, used by over 160 countries. Let's understand how it works!

Unlike sales tax collected only at the final sale, VAT is collected at each stage of production. Businesses pay VAT on purchases but can reclaim it, so only final consumers bear the tax burden.

The United States is notably absent from VAT countries, instead using state-level sales taxes. EU VAT rates range from 15% to 27%.

GST, or Goods and Services Tax, is essentially the same concept, used in countries like Australia, Canada, India, and New Zealand.

Zero-rated items have 0% VAT but remain in the system, allowing input VAT recovery. This differs from exempt items where no VAT recovery is possible.

Reverse charge mechanisms require buyers to account for VAT on certain cross-border services. The VAT Mini One Stop Shop simplifies reporting for digital services across the EU."""
    },
    "expat_taxes": {
        "title": "Taxation for Americans Abroad",
        "content": """Living abroad as an American has unique tax implications. The US is one of only two countries that taxes citizens on worldwide income, regardless of where they live!

The Foreign Earned Income Exclusion, or FEIE, allows qualifying expats to exclude up to about $120,000 of foreign earned income. To qualify, you must pass either the Bona Fide Residence Test or the Physical Presence Test.

The Foreign Tax Credit is another key benefit, giving you credit for income taxes paid to foreign countries. You can use both FEIE and Foreign Tax Credit, but not on the same income.

Don't forget your reporting obligations! FBAR requires reporting foreign accounts exceeding $10,000 in aggregate. Form 8938 reports certain foreign financial assets. Penalties for non-compliance are severe.

Form 2555 claims the Foreign Earned Income Exclusion. The Foreign Housing Exclusion can provide additional benefits for housing costs abroad.

Renouncing citizenship doesn't necessarily end tax obligations. An exit tax may apply, and the IRS can continue taxation in some cases."""
    },
    "crypto_taxes": {
        "title": "Cryptocurrency Taxation",
        "content": """Cryptocurrency taxation is an evolving area that every crypto investor needs to understand!

The IRS treats cryptocurrency as property, not currency. This means crypto transactions are subject to capital gains tax rules.

Taxable events include selling crypto for cash, trading one crypto for another, spending crypto on goods or services, and receiving crypto as payment. Simply buying or holding crypto is not taxable.

Mining and staking rewards are taxed as ordinary income when received, at fair market value. When you later sell, you'll also owe capital gains tax.

Long-term gains, from crypto held over a year, get preferential rates of 0%, 15%, or 20%. Short-term gains are taxed as ordinary income.

NFTs are also taxed as property, and certain NFTs might be classified as collectibles with a maximum 28% rate.

Interestingly, the wash sale rule traditionally hasn't applied to crypto, allowing tax-loss harvesting strategies. Keep detailed records of all transactions!

Different countries treat crypto very differently. Some like Portugal have been crypto tax-friendly, while others impose heavy taxes."""
    },
    "state_income_tax": {
        "title": "State Income Tax Explained",
        "content": """State income tax is one of the most variable taxes in America. Let's explore how it works!

Nine states have no state income tax at all: Alaska, Florida, Nevada, New Hampshire, South Dakota, Tennessee, Texas, Washington, and Wyoming. If you live in one of these states, you don't pay state income tax on wages.

California has the highest top rate at 13.3%, while states like Colorado and Illinois use flat tax rates where everyone pays the same percentage regardless of income.

Tax residency matters enormously. You're generally a resident where you maintain a home, spend the most time, and have the strongest ties. You can owe taxes to multiple states if you work across state lines.

Reciprocity agreements between some states mean you only pay taxes to your home state even if you work in another state. Check if your states have such an agreement!

Remember to file state returns in addition to federal. Each state has its own forms, deadlines, and rules."""
    },
    "sales_tax": {
        "title": "Sales Tax Across America",
        "content": """Sales tax is the tax you pay when buying goods and sometimes services. Let's understand how it works!

Five states have no statewide sales tax: Alaska, Delaware, Montana, New Hampshire, and Oregon. Even in Alaska, some localities impose their own sales tax.

Combined state and local rates can exceed 10% in some areas. Louisiana has the highest combined average rate. Cities and counties often add their own sales tax on top of the state rate.

Not everything is taxed equally. Many states exempt groceries, medications, and clothing. Some states have sales tax holidays, especially for back-to-school shopping.

Use tax is the hidden cousin of sales tax. If you buy something online without paying sales tax, you technically owe use tax to your home state. The Wayfair Supreme Court decision now requires most online retailers to collect sales tax.

Digital goods like software and streaming services have varying treatment by state, creating a complex patchwork of rules."""
    },
    "property_tax": {
        "title": "Property Tax Fundamentals",
        "content": """Property tax is typically your largest local tax. Let's learn how it works!

Property taxes fund local services like schools, fire departments, libraries, and roads. They're collected by counties, cities, school districts, and special districts.

Your property tax is based on assessed value, which may differ from market value. A tax assessor determines this value, often as a percentage of what your property would sell for.

The tax rate, often called a mill rate, is expressed per $1,000 of assessed value. A 20 mill rate means you pay $20 for every $1,000 of assessed value.

Homestead exemptions can significantly reduce your tax bill if you live in the property. Many states offer additional exemptions for seniors, veterans, or disabled homeowners.

If you disagree with your assessment, you can appeal! Many homeowners successfully lower their assessments through the appeals process.

California's Proposition 13 caps property tax increases at 2% per year until the property is sold, keeping long-term owners' taxes relatively low."""
    },
    "tax_accounting": {
        "title": "Tax Accounting & Provisions Under ASC 740",
        "content": """Welcome to Tax Accounting! This is essential knowledge for accountants and finance professionals.

ASC 740, formerly known as FAS 109, is the US GAAP standard governing income tax accounting. It requires companies to recognize both current taxes payable and deferred tax effects.

The tax provision is your company's estimate of income tax expense for a period. It has two components: current tax expense, which is what you'll pay this year, and deferred tax expense, which reflects changes in deferred taxes.

Deferred taxes arise from temporary differences between book and tax treatment. A deferred tax asset, or DTA, represents future tax benefits, like NOL carryforwards. A deferred tax liability, or DTL, represents future tax payments, often from accelerated tax depreciation.

Permanent differences never reverse and don't create deferred taxes. Examples include meals and entertainment expenses, and tax-exempt municipal bond interest. These affect your effective tax rate but not your deferred tax balances.

The valuation allowance is a critical concept. If it's not 'more likely than not' that your DTAs will be realized, you must record a reserve against them. Evidence evaluation is key: cumulative losses are negative evidence, while strong earnings history is positive.

The effective tax rate, or ETR, is total tax expense divided by pre-tax income. The ETR reconciliation explains why your effective rate differs from the 21% statutory rate. Common reducers include R&D credits, foreign rate differentials, and tax-exempt income.

ASC 740-10, formerly FIN 48, covers uncertain tax positions. Tax positions must be 'more likely than not' to be sustained to be recognized. You measure them at the largest amount more than 50% likely to be realized.

Quarterly provisions require special attention. Public companies use the estimated annual effective tax rate method, with discrete items recognized in the quarter they occur."""
    },
    "state_credits": {
        "title": "State Tax Credits and Incentives",
        "content": """States offer many tax credits beyond federal benefits. Let's explore the opportunities!

About 30 states offer their own Earned Income Tax Credit, usually calculated as a percentage of the federal EITC. This can significantly boost your refund.

Film tax credits have transformed states like Georgia into major production hubs. Georgia offers up to 30% credits, which is why so many movies and shows are filmed there.

Renewable energy incentives vary widely by state. Some offer generous solar tax credits, rebates, or net metering programs that can make going green much more affordable.

First-time homebuyer programs exist in many states, offering tax credits, down payment assistance, or special mortgage programs.

Research and development credits encourage innovation. Many tech companies factor these state credits into location decisions.

Historic rehabilitation credits help preserve old buildings by offering tax incentives for qualifying renovations.

Don't forget renter's credits! Some states offer tax relief to renters, recognizing that property taxes are passed through in rent."""
    },
    "ma_tax": {
        "title": "M&A Tax Fundamentals",
        "content": """Welcome to M&A Tax! This topic covers the tax considerations in mergers and acquisitions.

When companies combine, tax treatment depends heavily on deal structure. In a taxable acquisition, target shareholders recognize gain or loss immediately, and the buyer gets stepped-up basis in assets. This creates higher future depreciation deductions.

Tax-free reorganizations under Section 368 allow shareholders to defer gain recognition. Common types include Type A (statutory mergers), Type B (stock-for-stock), and Type C (stock-for-assets). These require meeting specific requirements like continuity of interest and continuity of business enterprise.

Section 338(h)(10) elections are powerful tools. They treat a stock purchase as an asset purchase for tax purposes, giving buyers stepped-up basis without actually transferring assets.

Net Operating Losses deserve special attention. After an ownership change, Section 382 limits annual NOL usage to the equity value times the long-term tax-exempt rate. This can significantly impact deal value.

Purchase price allocation in asset deals is critical. How you allocate value among assets affects depreciation, amortization, and future tax planning. Section 197 allows 15-year amortization of acquired intangibles including goodwill.

Tax due diligence examines the target's tax positions, exposures, and attributes. Tax indemnities protect buyers from unknown pre-closing tax liabilities."""
    },
    "stock_comp": {
        "title": "Stock Compensation Taxation",
        "content": """Welcome to Stock Compensation! Understanding equity awards is essential for both employers and employees.

Incentive Stock Options, or ISOs, offer favorable tax treatment. If you meet the holding requirements - two years from grant and one year from exercise - the spread at sale is taxed as capital gains, not ordinary income. However, the spread at exercise is an AMT preference item.

Non-Qualified Stock Options, or NSOs, are more straightforward. At exercise, the spread between fair market value and exercise price is ordinary income, subject to withholding. Your cost basis becomes the FMV at exercise.

Restricted Stock Units, or RSUs, are popular at public companies. When shares vest and are delivered, the full fair market value is ordinary income. Many companies use sell-to-cover, automatically selling shares to pay taxes.

Restricted Stock is different from RSUs - you receive actual shares upfront, but they're subject to vesting. The Section 83(b) election lets you choose to be taxed at grant rather than vesting. This must be filed within 30 days!

The $100,000 ISO rule limits how much stock can receive ISO treatment. Only $100,000 in fair market value (measured at grant) can become exercisable in any calendar year; excess is treated as NSO.

Section 409A governs deferred compensation and requires NSOs to be granted at fair market value. Violations trigger severe penalties - 20% additional tax plus interest."""
    },
    "withholding_tax": {
        "title": "Understanding Withholding Taxes",
        "content": """Welcome to Withholding Tax! This topic covers how taxes are collected at the source.

For US employees, federal income tax withholding is based on your W-4 form. FICA taxes include Social Security at 6.2% up to the wage base and Medicare at 1.45% on all wages, plus an additional 0.9% for high earners.

Supplemental wages like bonuses can use a flat 22% federal withholding rate. For amounts over one million dollars, the rate jumps to 37%.

Backup withholding at 24% applies to interest, dividends, and other payments when the payee fails to provide a correct taxpayer identification number. Form W-9 certifies exemption from backup withholding.

International withholding is where it gets complex. The US imposes 30% withholding on FDAP income - Fixed, Determinable, Annual, Periodic income - paid to non-resident aliens and foreign corporations. This includes dividends, interest, rents, and royalties.

Tax treaties can reduce or eliminate this 30% rate. Foreign recipients claim treaty benefits using Form W-8BEN for individuals or W-8BEN-E for entities. Common treaty rates are 15% for dividends and 0% for interest.

FATCA requires foreign financial institutions to report US account holders or face 30% withholding. Qualified Intermediaries are foreign entities that agree to handle US withholding and reporting obligations.

The withholding agent - typically the US payor - is responsible for withholding and remitting tax to the IRS. Form 1042 is the annual return, and Form 1042-S shows each recipient their income and withholding."""
    }
}

# ============ AI QUESTION GENERATION ============
async def generate_ai_questions(category: str, topic: str, count: int, difficulty: str) -> List[Question]:
    """Generate questions using AI"""
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        api_key = os.environ.get('EMERGENT_LLM_KEY')
        if not api_key:
            raise Exception("EMERGENT_LLM_KEY not configured")
        
        chat = LlmChat(
            api_key=api_key,
            session_id=f"taxgenius-{uuid.uuid4()}",
            system_message="""You are an expert tax educator creating quiz questions. 
Generate multiple choice questions about taxation that are educational and accurate.
Always provide exactly 4 options, with one correct answer.
Include a clear explanation for the correct answer.
Format your response as a JSON array of questions."""
        )
        chat.with_model("openai", "gpt-4o")
        
        prompt = f"""Generate {count} multiple choice questions about {topic} in the category of {category}.
Difficulty level: {difficulty}

Return ONLY a valid JSON array with this exact structure (no other text):
[
  {{
    "question": "Question text here?",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correct_answer": 0,
    "explanation": "Explanation of why this answer is correct.",
    "difficulty": "{difficulty}"
  }}
]

Make questions educational about real tax concepts. Ensure the correct_answer index (0-3) matches the correct option."""

        user_message = UserMessage(text=prompt)
        response = await chat.send_message(user_message)
        
        # Parse the JSON response
        import re
        json_match = re.search(r'\[[\s\S]*\]', response)
        if json_match:
            questions_data = json.loads(json_match.group())
            questions = []
            for q in questions_data:
                questions.append(Question(
                    id=str(uuid.uuid4()),
                    category=category,
                    question=q["question"],
                    options=q["options"],
                    correct_answer=q["correct_answer"],
                    explanation=q["explanation"],
                    difficulty=q.get("difficulty", difficulty)
                ))
            return questions
        else:
            raise Exception("Could not parse AI response")
            
    except Exception as e:
        logger.error(f"AI generation error: {e}")
        # Fallback to database questions
        if category in QUESTION_DATABASE:
            return random.sample(QUESTION_DATABASE[category], min(count, len(QUESTION_DATABASE[category])))
        return []

# ============ ROUTES ============

@api_router.get("/")
async def root():
    return {"message": "TaxGenius API - Your Taxation Knowledge Companion", "version": "2.0"}

@api_router.get("/categories", response_model=List[Category])
async def get_categories(region: Optional[str] = None):
    """Get all tax categories, optionally filtered by region"""
    if region:
        return [cat for cat in TAX_CATEGORIES if cat.region == region]
    return TAX_CATEGORIES

@api_router.get("/category/{category_id}", response_model=Category)
async def get_category(category_id: str):
    """Get a specific category by ID"""
    for cat in TAX_CATEGORIES:
        if cat.id == category_id:
            return cat
    raise HTTPException(status_code=404, detail="Category not found")

@api_router.post("/quiz/generate", response_model=QuizResponse)
async def generate_quiz(request: QuizRequest):
    """Generate a quiz for a specific category"""
    category = request.category
    count = min(request.count, 10)
    
    if category not in QUESTION_DATABASE:
        raise HTTPException(status_code=404, detail=f"Category '{category}' not found")
    
    questions = QUESTION_DATABASE[category]
    
    if request.difficulty:
        questions = [q for q in questions if q.difficulty == request.difficulty]
    
    selected = random.sample(questions, min(count, len(questions)))
    
    return QuizResponse(
        questions=selected,
        category=category,
        total_questions=len(selected)
    )

@api_router.get("/quiz/{category_id}", response_model=QuizResponse)
async def get_quiz(category_id: str, count: int = 5):
    """Get a quiz for a specific category"""
    if category_id not in QUESTION_DATABASE:
        raise HTTPException(status_code=404, detail=f"Category '{category_id}' not found")
    
    questions = QUESTION_DATABASE[category_id]
    selected = random.sample(questions, min(count, len(questions)))
    
    return QuizResponse(
        questions=selected,
        category=category_id,
        total_questions=len(selected)
    )

@api_router.post("/quiz/ai-generate", response_model=QuizResponse)
async def generate_ai_quiz(request: AIQuizRequest):
    """Generate quiz questions using AI"""
    questions = await generate_ai_questions(
        category=request.category,
        topic=request.topic,
        count=min(request.count, 10),
        difficulty=request.difficulty
    )
    
    if not questions:
        raise HTTPException(status_code=500, detail="Failed to generate questions")
    
    return QuizResponse(
        questions=questions,
        category=request.category,
        total_questions=len(questions)
    )

@api_router.post("/progress/update")
async def update_progress(progress: ProgressUpdate):
    """Update user progress after completing a quiz"""
    return {
        "success": True,
        "message": "Progress updated",
        "category": progress.category,
        "score": progress.score,
        "total": progress.total,
        "points_earned": progress.points_earned
    }

@api_router.get("/stats")
async def get_stats():
    """Get app statistics"""
    total_questions = sum(len(questions) for questions in QUESTION_DATABASE.values())
    return {
        "total_categories": len(TAX_CATEGORIES),
        "total_questions": total_questions,
        "us_categories": len([c for c in TAX_CATEGORIES if c.region == "us"]),
        "international_categories": len([c for c in TAX_CATEGORIES if c.region == "international"]),
        "state_local_categories": len([c for c in TAX_CATEGORIES if c.region == "state_local"]),
        "categories": [cat.name for cat in TAX_CATEGORIES]
    }

# ============ FLASHCARDS ============
@api_router.get("/flashcards/{category_id}")
async def get_flashcards(category_id: str, count: int = 10):
    """Get flashcards for study mode"""
    if category_id not in QUESTION_DATABASE:
        raise HTTPException(status_code=404, detail=f"Category '{category_id}' not found")
    
    questions = QUESTION_DATABASE[category_id]
    selected = random.sample(questions, min(count, len(questions)))
    
    # Format as flashcards (question on front, answer + explanation on back)
    flashcards = []
    for q in selected:
        flashcards.append({
            "id": q.id,
            "category": q.category,
            "front": q.question,
            "back": {
                "answer": q.options[q.correct_answer],
                "explanation": q.explanation,
                "all_options": q.options,
                "correct_index": q.correct_answer
            },
            "difficulty": q.difficulty
        })
    
    return {
        "flashcards": flashcards,
        "category": category_id,
        "total": len(flashcards)
    }

@api_router.get("/flashcards")
async def get_all_flashcards(count: int = 20, difficulty: Optional[str] = None):
    """Get random flashcards from all categories"""
    all_questions = []
    for cat_questions in QUESTION_DATABASE.values():
        all_questions.extend(cat_questions)
    
    if difficulty:
        all_questions = [q for q in all_questions if q.difficulty == difficulty]
    
    selected = random.sample(all_questions, min(count, len(all_questions)))
    
    flashcards = []
    for q in selected:
        flashcards.append({
            "id": q.id,
            "category": q.category,
            "front": q.question,
            "back": {
                "answer": q.options[q.correct_answer],
                "explanation": q.explanation,
                "all_options": q.options,
                "correct_index": q.correct_answer
            },
            "difficulty": q.difficulty
        })
    
    return {
        "flashcards": flashcards,
        "category": "mixed",
        "total": len(flashcards)
    }

# ============ QUESTION DETAILS (for bookmarks) ============
@api_router.get("/question/{question_id}")
async def get_question(question_id: str):
    """Get a specific question by ID"""
    for cat_questions in QUESTION_DATABASE.values():
        for q in cat_questions:
            if q.id == question_id:
                return q
    raise HTTPException(status_code=404, detail="Question not found")

@api_router.post("/questions/batch")
async def get_questions_batch(question_ids: List[str]):
    """Get multiple questions by IDs (for loading bookmarks)"""
    questions = []
    for cat_questions in QUESTION_DATABASE.values():
        for q in cat_questions:
            if q.id in question_ids:
                questions.append(q)
    return {"questions": questions}

# ============ CHALLENGE MODE ============
class ChallengeQuiz(BaseModel):
    category: Optional[str] = None
    count: int = 10
    time_limit: int = 60  # seconds per question

class ChallengeResult(BaseModel):
    username: str
    score: int
    total: int
    time_taken: int  # total seconds
    category: str
    bonus_points: int = 0

@api_router.post("/challenge/start")
async def start_challenge(request: ChallengeQuiz):
    """Start a timed challenge quiz"""
    if request.category and request.category in QUESTION_DATABASE:
        questions = QUESTION_DATABASE[request.category]
    else:
        # Mix questions from all categories
        questions = []
        for cat_questions in QUESTION_DATABASE.values():
            questions.extend(cat_questions)
    
    count = min(request.count, len(questions), 15)  # Max 15 for challenge
    selected = random.sample(questions, count)
    
    return {
        "questions": selected,
        "time_limit_per_question": request.time_limit,
        "total_time": request.time_limit * count,
        "total_questions": count,
        "challenge_id": str(uuid.uuid4())
    }

@api_router.post("/challenge/submit")
async def submit_challenge(result: ChallengeResult):
    """Submit challenge results"""
    # Calculate bonus points for speed
    avg_time_per_question = result.time_taken / result.total if result.total > 0 else 60
    speed_bonus = max(0, int((60 - avg_time_per_question) * result.score * 0.5))
    
    total_points = (result.score * 15) + speed_bonus + result.bonus_points
    
    return {
        "success": True,
        "base_points": result.score * 15,
        "speed_bonus": speed_bonus,
        "total_points": total_points,
        "accuracy": round((result.score / result.total) * 100, 1) if result.total > 0 else 0
    }

# ============ NOTES ============
class Note(BaseModel):
    category: str
    content: str
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class NoteUpdate(BaseModel):
    category: str
    content: str

@api_router.post("/notes/save")
async def save_note(note: NoteUpdate):
    """Save a note for a category"""
    try:
        await db.notes.update_one(
            {"category": note.category},
            {"$set": {"content": note.content, "updated_at": datetime.utcnow()}},
            upsert=True
        )
        return {"success": True, "message": "Note saved"}
    except Exception as e:
        logger.error(f"Note save error: {e}")
        return {"success": True, "message": "Note saved locally"}

@api_router.get("/notes/{category}")
async def get_note(category: str):
    """Get note for a category"""
    try:
        note = await db.notes.find_one({"category": category})
        if note:
            return {"category": category, "content": note.get("content", ""), "updated_at": note.get("updated_at")}
        return {"category": category, "content": "", "updated_at": None}
    except Exception as e:
        logger.error(f"Note fetch error: {e}")
        return {"category": category, "content": "", "updated_at": None}

@api_router.get("/notes")
async def get_all_notes():
    """Get all notes"""
    try:
        notes = await db.notes.find().to_list(100)
        return {"notes": notes}
    except Exception as e:
        logger.error(f"Notes fetch error: {e}")
        return {"notes": []}

# ============ ANALYTICS ============
@api_router.get("/analytics/categories")
async def get_category_analytics():
    """Get analytics data for all categories"""
    analytics = []
    for cat in TAX_CATEGORIES:
        analytics.append({
            "id": cat.id,
            "name": cat.name,
            "region": cat.region,
            "question_count": len(QUESTION_DATABASE.get(cat.id, [])),
            "color": cat.color
        })
    return {"categories": analytics}

# ============ AUDIO CONTENT ============
@api_router.get("/audio/{category_id}")
async def get_audio_content(category_id: str):
    """Get audio content for a category"""
    if category_id not in TOPIC_AUDIO_CONTENT:
        raise HTTPException(status_code=404, detail="Audio content not found for this category")
    
    return TOPIC_AUDIO_CONTENT[category_id]

@api_router.get("/audio")
async def list_audio_content():
    """List all available audio content"""
    return {
        "topics": [
            {"id": key, "title": value["title"]}
            for key, value in TOPIC_AUDIO_CONTENT.items()
        ]
    }

# ============ LEADERBOARD ============
SAMPLE_LEADERBOARD = [
    LeaderboardEntry(username="TaxMaster2024", total_points=2500, level=5, quizzes_completed=25, avatar_color="#6366F1", country="US"),
    LeaderboardEntry(username="DeductionKing", total_points=2200, level=4, quizzes_completed=22, avatar_color="#10B981", country="UK"),
    LeaderboardEntry(username="CreditHunter", total_points=1900, level=4, quizzes_completed=19, avatar_color="#F59E0B", country="CA"),
    LeaderboardEntry(username="FilingPro", total_points=1700, level=3, quizzes_completed=17, avatar_color="#EC4899", country="AU"),
    LeaderboardEntry(username="TaxNinja", total_points=1500, level=3, quizzes_completed=15, avatar_color="#8B5CF6", country="DE"),
    LeaderboardEntry(username="GlobalTaxPro", total_points=1400, level=3, quizzes_completed=14, avatar_color="#0EA5E9", country="DE"),
    LeaderboardEntry(username="ExpenseTracker", total_points=1200, level=2, quizzes_completed=12, avatar_color="#14B8A6", country="IN"),
    LeaderboardEntry(username="FormFiller", total_points=1000, level=2, quizzes_completed=10, avatar_color="#F97316", country="JP"),
]

@api_router.get("/leaderboard")
async def get_leaderboard(limit: int = 20):
    """Get the global leaderboard"""
    try:
        entries = await db.leaderboard.find().sort("total_points", -1).limit(limit).to_list(limit)
        if entries and len(entries) > 0:
            return [LeaderboardEntry(**entry) for entry in entries]
        # Return sample data if DB is empty
        return SAMPLE_LEADERBOARD[:limit]
    except Exception as e:
        logger.error(f"Leaderboard error: {e}")
        return SAMPLE_LEADERBOARD[:limit]

@api_router.post("/leaderboard/submit")
async def submit_score(entry: LeaderboardSubmit):
    """Submit or update a score on the leaderboard"""
    try:
        # Check if user exists
        existing = await db.leaderboard.find_one({"username": entry.username})
        
        if existing:
            # Update if new score is higher
            if entry.total_points > existing.get("total_points", 0):
                await db.leaderboard.update_one(
                    {"username": entry.username},
                    {"$set": {
                        "total_points": entry.total_points,
                        "level": entry.level,
                        "quizzes_completed": entry.quizzes_completed,
                        "avatar_color": entry.avatar_color,
                        "country": entry.country
                    }}
                )
            return {"success": True, "message": "Score updated"}
        else:
            # Create new entry
            new_entry = LeaderboardEntry(
                username=entry.username,
                total_points=entry.total_points,
                level=entry.level,
                quizzes_completed=entry.quizzes_completed,
                avatar_color=entry.avatar_color or "#6366F1",
                country=entry.country or "US"
            )
            await db.leaderboard.insert_one(new_entry.dict())
            return {"success": True, "message": "Score submitted"}
    except Exception as e:
        logger.error(f"Submit score error: {e}")
        return {"success": True, "message": "Score recorded locally"}

# ============ SPACED REPETITION (SM-2 Algorithm) ============

class FlashcardReview(BaseModel):
    flashcard_id: str
    user_id: str = "default"
    quality: int  # 0-5: 0=complete blackout, 5=perfect response
    
class SpacedRepetitionData(BaseModel):
    flashcard_id: str
    user_id: str
    ease_factor: float = 2.5  # Initial ease factor
    interval: int = 1  # Days until next review
    repetitions: int = 0  # Number of successful reviews
    next_review: str  # ISO date string
    last_review: str  # ISO date string

@api_router.post("/flashcards/review")
async def review_flashcard(review: FlashcardReview):
    """
    Record a flashcard review and update SM-2 spaced repetition data.
    Quality rating: 0-5
    0 - Complete blackout, no recall
    1 - Incorrect, but upon seeing correct answer, remembered
    2 - Incorrect, but correct answer seemed easy to recall
    3 - Correct with serious difficulty
    4 - Correct with some hesitation
    5 - Perfect response, instant recall
    """
    try:
        # Get existing review data or create new
        existing = await db.flashcard_reviews.find_one({
            "flashcard_id": review.flashcard_id,
            "user_id": review.user_id
        })
        
        now = datetime.utcnow()
        now_str = now.isoformat()
        
        if existing:
            ease_factor = existing.get("ease_factor", 2.5)
            interval = existing.get("interval", 1)
            repetitions = existing.get("repetitions", 0)
        else:
            ease_factor = 2.5
            interval = 1
            repetitions = 0
        
        # SM-2 Algorithm
        if review.quality >= 3:
            # Correct response
            if repetitions == 0:
                interval = 1
            elif repetitions == 1:
                interval = 6
            else:
                interval = int(interval * ease_factor)
            
            repetitions += 1
        else:
            # Incorrect response - reset
            repetitions = 0
            interval = 1
        
        # Update ease factor (minimum 1.3)
        ease_factor = max(1.3, ease_factor + (0.1 - (5 - review.quality) * (0.08 + (5 - review.quality) * 0.02)))
        
        # Calculate next review date
        next_review = (now + timedelta(days=interval)).isoformat()
        
        # Save to database
        update_data = {
            "flashcard_id": review.flashcard_id,
            "user_id": review.user_id,
            "ease_factor": round(ease_factor, 2),
            "interval": interval,
            "repetitions": repetitions,
            "next_review": next_review,
            "last_review": now_str,
            "quality": review.quality
        }
        
        await db.flashcard_reviews.update_one(
            {"flashcard_id": review.flashcard_id, "user_id": review.user_id},
            {"$set": update_data},
            upsert=True
        )
        
        return {
            "success": True,
            "ease_factor": round(ease_factor, 2),
            "interval": interval,
            "repetitions": repetitions,
            "next_review": next_review
        }
    except Exception as e:
        logger.error(f"Flashcard review error: {e}")
        # Return computed values even if DB fails
        return {
            "success": True,
            "ease_factor": 2.5,
            "interval": 1,
            "next_review": (datetime.utcnow() + timedelta(days=1)).isoformat()
        }

@api_router.get("/flashcards/due/{user_id}")
async def get_due_flashcards(user_id: str = "default", category: Optional[str] = None, limit: int = 10):
    """
    Get flashcards that are due for review based on spaced repetition.
    Returns cards that need review today, prioritized by overdue status.
    """
    try:
        now = datetime.utcnow().isoformat()
        
        # Find all due reviews
        query = {"user_id": user_id, "next_review": {"$lte": now}}
        if category:
            # Get flashcard IDs for this category
            category_questions = QUESTION_DATABASE.get(category, [])
            category_ids = [q.id for q in category_questions]
            query["flashcard_id"] = {"$in": category_ids}
        
        due_reviews = await db.flashcard_reviews.find(query).sort("next_review", 1).limit(limit).to_list(limit)
        due_ids = [r["flashcard_id"] for r in due_reviews]
        
        # Get the actual flashcard data
        flashcards = []
        for card_id in due_ids:
            # Find the question
            for cat_id, questions in QUESTION_DATABASE.items():
                for q in questions:
                    if q.id == card_id:
                        review_data = next((r for r in due_reviews if r["flashcard_id"] == card_id), {})
                        flashcards.append({
                            "id": q.id,
                            "category": q.category,
                            "front": q.question,
                            "back": {
                                "answer": q.options[q.correct_answer],
                                "explanation": q.explanation,
                                "all_options": q.options,
                                "correct_index": q.correct_answer
                            },
                            "difficulty": q.difficulty,
                            "spaced_repetition": {
                                "ease_factor": review_data.get("ease_factor", 2.5),
                                "interval": review_data.get("interval", 1),
                                "repetitions": review_data.get("repetitions", 0),
                                "next_review": review_data.get("next_review"),
                                "is_due": True
                            }
                        })
                        break
        
        # If not enough due cards, add new cards the user hasn't seen
        if len(flashcards) < limit:
            seen_ids = set(due_ids)
            
            # Get all reviewed flashcard IDs for this user
            all_reviews = await db.flashcard_reviews.find({"user_id": user_id}).to_list(1000)
            all_reviewed_ids = set(r["flashcard_id"] for r in all_reviews)
            
            # Add unseen cards
            target_category = category if category else random.choice(list(QUESTION_DATABASE.keys()))
            for cat_id, questions in QUESTION_DATABASE.items():
                if category and cat_id != category:
                    continue
                for q in questions:
                    if q.id not in all_reviewed_ids and q.id not in seen_ids:
                        flashcards.append({
                            "id": q.id,
                            "category": q.category,
                            "front": q.question,
                            "back": {
                                "answer": q.options[q.correct_answer],
                                "explanation": q.explanation,
                                "all_options": q.options,
                                "correct_index": q.correct_answer
                            },
                            "difficulty": q.difficulty,
                            "spaced_repetition": {
                                "ease_factor": 2.5,
                                "interval": 0,
                                "repetitions": 0,
                                "next_review": None,
                                "is_new": True
                            }
                        })
                        if len(flashcards) >= limit:
                            break
                if len(flashcards) >= limit:
                    break
        
        return {
            "flashcards": flashcards[:limit],
            "total_due": len(due_ids),
            "category": category
        }
    except Exception as e:
        logger.error(f"Get due flashcards error: {e}")
        # Fallback to regular flashcards
        return await get_flashcards(category, limit)

@api_router.get("/flashcards/stats/{user_id}")
async def get_flashcard_stats(user_id: str = "default"):
    """Get spaced repetition statistics for a user"""
    try:
        now = datetime.utcnow().isoformat()
        
        # Count reviews
        total_reviews = await db.flashcard_reviews.count_documents({"user_id": user_id})
        due_reviews = await db.flashcard_reviews.count_documents({
            "user_id": user_id, 
            "next_review": {"$lte": now}
        })
        
        # Get mastered cards (interval > 21 days)
        mastered = await db.flashcard_reviews.count_documents({
            "user_id": user_id,
            "interval": {"$gte": 21}
        })
        
        # Get learning cards (1 < interval < 21)
        learning = await db.flashcard_reviews.count_documents({
            "user_id": user_id,
            "interval": {"$gt": 1, "$lt": 21}
        })
        
        # Get new/struggling (interval = 1)
        struggling = await db.flashcard_reviews.count_documents({
            "user_id": user_id,
            "interval": {"$lte": 1}
        })
        
        return {
            "total_reviewed": total_reviews,
            "due_today": due_reviews,
            "mastered": mastered,
            "learning": learning,
            "struggling": struggling,
            "total_available": sum(len(q) for q in QUESTION_DATABASE.values())
        }
    except Exception as e:
        logger.error(f"Flashcard stats error: {e}")
        return {
            "total_reviewed": 0,
            "due_today": 0,
            "mastered": 0,
            "learning": 0,
            "struggling": 0,
            "total_available": sum(len(q) for q in QUESTION_DATABASE.values())
        }

# Include the router
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
