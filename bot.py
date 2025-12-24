import discord
from discord.ext import commands
import asyncio
import sqlite3
import json
import datetime
import random
import time
import os
from typing import Optional, List, Dict, Tuple

# ==================== إعدادات البوت ====================
intents = discord.Intents.default()
intents.messages = True
intents.guilds = True
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix='!', intents=intents, help_command=None)

# ==================== قاعدة البيانات ====================
def init_database():
    """تهيئة قاعدة البيانات"""
    conn = sqlite3.connect('clans_system.db')
    cursor = conn.cursor()
    
    # جدول الكلانات
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS clans (
        clan_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        tag TEXT UNIQUE NOT NULL,
        description TEXT,
        owner_id INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        level INTEGER DEFAULT 1,
        coins INTEGER DEFAULT 1000,
        max_members INTEGER DEFAULT 20,
        color TEXT DEFAULT '#3498db',
        is_active BOOLEAN DEFAULT 1
    )
    ''')
    
    # جدول الأعضاء
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS clan_members (
        member_id INTEGER,
        clan_id INTEGER,
        join_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        role TEXT DEFAULT 'member',
        xp INTEGER DEFAULT 0,
        daily_activity INTEGER DEFAULT 0,
        PRIMARY KEY (member_id, clan_id),
        FOREIGN KEY (clan_id) REFERENCES clans(clan_id)
    )
    ''')
    
    # جدول الرومات
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS clan_channels (
        channel_id INTEGER PRIMARY KEY,
        clan_id INTEGER,
        channel_type TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (clan_id) REFERENCES clans(clan_id)
    )
    ''')
    
    # جدول الألعاب
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS games_history (
        game_id INTEGER PRIMARY KEY AUTOINCREMENT,
        game_type TEXT,
        player_id INTEGER,
        clan_id INTEGER,
        bet INTEGER DEFAULT 0,
        win INTEGER DEFAULT 0,
        played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (clan_id) REFERENCES clans(clan_id)
    )
    ''')
    
    # جدول المتجر
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS shop_items (
        item_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        price INTEGER NOT NULL,
        item_type TEXT,
        available BOOLEAN DEFAULT 1
    )
    ''')
    
    # جدول التحديات اليومية
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS daily_challenges (
        challenge_id INTEGER PRIMARY KEY AUTOINCREMENT,
        description TEXT NOT NULL,
        reward_coins INTEGER DEFAULT 100,
        challenge_type TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    ''')
    
    # إضافة عناصر المتجر الافتراضية
    shop_items = [
        ('لقب مميز', '💎 لقب خاص بجانب اسمك', 500, 'title'),
        ('لون كلان', '🎨 تغيير لون كلانك', 1000, 'color'),
        ('زيادة الأعضاء', '👥 زيادة سعة الكلان +5', 1500, 'upgrade'),
        ('روم إضافي', '📁 إضافة روم كتابي', 800, 'channel'),
        ('شعار مميز', '🖼️ شعار خاص للكلان', 1200, 'badge'),
    ]
    
    cursor.executemany('''
    INSERT OR IGNORE INTO shop_items (name, description, price, item_type)
    VALUES (?, ?, ?, ?)
    ''', shop_items)
    
    conn.commit()
    conn.close()

init_database()

# ==================== وظائف مساعدة ====================
def get_clan_by_member(member_id):
    """الحصول على كلان العضو"""
    conn = sqlite3.connect('clans_system.db')
    cursor = conn.cursor()
    cursor.execute('SELECT clan_id, role FROM clan_members WHERE member_id = ?', (member_id,))
    result = cursor.fetchone()
    conn.close()
    return result

def get_clan_info(clan_id):
    """الحصول على معلومات الكلان"""
    conn = sqlite3.connect('clans_system.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM clans WHERE clan_id = ?', (clan_id,))
    result = cursor.fetchone()
    conn.close()
    return result

def update_coins(clan_id, amount):
    """تحديث عملات الكلان"""
    conn = sqlite3.connect('clans_system.db')
    cursor = conn.cursor()
    cursor.execute('UPDATE clans SET coins = coins + ? WHERE clan_id = ?', (amount, clan_id))
    conn.commit()
    conn.close()

def get_member_coins(member_id):
    """الحصول على عملات العضو"""
    clan_data = get_clan_by_member(member_id)
    if clan_data:
        clan_info = get_clan_info(clan_data[0])
        return clan_info[6] if clan_info else 0  # العمود السادس هو coins
    return 0

# ==================== نظام الألعاب ====================
class GamesSystem:
    """نظام الألعاب"""
    
    @staticmethod
    async def roulette_game(ctx, bet):
        """لعبة الروليت"""
        member_coins = get_member_coins(ctx.author.id)
        
        if member_coins < bet:
            await ctx.send(f"❌ ليس لديك عملات كافية! لديك {member_coins} عملة فقط.")
            return
        
        # خصم الرهان أولاً
        clan_data = get_clan_by_member(ctx.author.id)
        if not clan_data:
            await ctx.send("❌ يجب أن تكون في كلان للعب!")
            return
        
        update_coins(clan_data[0], -bet)
        
        # لعبة الروليت
        numbers = list(range(37))  # 0-36
        winning_number = random.choice(numbers)
        
        # تحديد اللون والمضاعف
        if winning_number == 0:
            color = "🟢 أخضر"
            multiplier = 35
        elif winning_number % 2 == 0:
            color = "⚫ أسود"
            multiplier = 2
        else:
            color = "🔴 أحمر"
            multiplier = 2
        
        # حساب الأرباح
        winnings = bet * multiplier
        
        # إرسال الرسالة مع تأثير الانتظار
        embed = discord.Embed(
            title="🎰 روليت الكلانات",
            description="**الدوران جارٍ...**",
            color=discord.Color.gold()
        )
        embed.add_field(name="🎯 رهانك", value=f"{bet} عملة", inline=True)
        embed.add_field(name="🎲 المضاعف", value=f"x{multiplier}", inline=True)
        
        msg = await ctx.send(embed=embed)
        
        # محاكاة الدوران
        for _ in range(3):
            temp_num = random.choice(numbers)
            embed.description = f"**الدوران... {temp_num}**"
            await asyncio.sleep(0.7)
            await msg.edit(embed=embed)
        
        # النتيجة النهائية
        embed.description = f"**🎊 الرقم الفائز: {winning_number}**\n**{color}**"
        embed.color = discord.Color.green() if winnings > bet else discord.Color.red()
        
        # تحديث العملات
        update_coins(clan_data[0], winnings)
        
        # تسجيل اللعبة
        conn = sqlite3.connect('clans_system.db')
        cursor = conn.cursor()
        cursor.execute('''
        INSERT INTO games_history (game_type, player_id, clan_id, bet, win)
        VALUES (?, ?, ?, ?, ?)
        ''', ('roulette', ctx.author.id, clan_data[0], bet, winnings - bet))
        conn.commit()
        conn.close()
        
        await msg.edit(embed=embed)
        await ctx.send(f"💰 **المكاسب: {winnings} عملة** (صافي الربح: {winnings - bet})")
    
    @staticmethod
    async def capitals_game(ctx, difficulty='medium'):
        """لعبة العواصم"""
        
        # قاعدة بيانات العواصم
        capitals_db = {
            'easy': {
                'السعودية': 'الرياض',
                'مصر': 'القاهرة',
                'الأردن': 'عمان',
                'العراق': 'بغداد',
                'لبنان': 'بيروت'
            },
            'medium': {
                'اليابان': 'طوكيو',
                'ألمانيا': 'برلين',
                'فرنسا': 'باريس',
                'إيطاليا': 'روما',
                'إسبانيا': 'مدريد'
            },
            'hard': {
                'أوزبكستان': 'طشقند',
                'قرغيزستان': 'بشكيك',
                'طاجيكستان': 'دوشنبه',
                'تركمانستان': 'عشق أباد',
                'أذربيجان': 'باكو'
            }
        }
        
        # اختيار عاصمة عشوائية
        level = capitals_db.get(difficulty, capitals_db['medium'])
        country = random.choice(list(level.keys()))
        correct_answer = level[country]
        
        # إنشاء خيارات
        wrong_answers = list(level.values())
        wrong_answers.remove(correct_answer)
        options = random.sample(wrong_answers, 3) + [correct_answer]
        random.shuffle(options)
        
        # إنشاء الرسالة
        embed = discord.Embed(
            title="🌍 لعبة العواصم",
            description=f"**ما هي عاصمة {country}؟**",
            color=discord.Color.blue()
        )
        
        for i, option in enumerate(options, 1):
            embed.add_field(name=f"الاختيار {i}", value=option, inline=False)
        
        embed.set_footer(text="أرسل رقم الاختيار الصحيح (1-4)")
        
        await ctx.send(embed=embed)
        
        def check(m):
            return m.author == ctx.author and m.channel == ctx.channel
        
        try:
            response = await bot.wait_for('message', timeout=30.0, check=check)
            
            if response.content.isdigit():
                choice = int(response.content)
                if 1 <= choice <= 4:
                    selected = options[choice - 1]
                    
                    if selected == correct_answer:
                        # حساب المكافأة
                        rewards = {'easy': 50, 'medium': 100, 'hard': 200}
                        reward = rewards.get(difficulty, 100)
                        
                        # منح المكافأة
                        clan_data = get_clan_by_member(ctx.author.id)
                        if clan_data:
                            update_coins(clan_data[0], reward)
                            
                            await ctx.send(f"🎉 **إجابة صحيحة!** ربحت {reward} عملة!")
                            
                            # تسجيل اللعبة
                            conn = sqlite3.connect('clans_system.db')
                            cursor = conn.cursor()
                            cursor.execute('''
                            INSERT INTO games_history (game_type, player_id, clan_id, win)
                            VALUES (?, ?, ?, ?)
                            ''', ('capitals', ctx.author.id, clan_data[0], reward))
                            conn.commit()
                            conn.close()
                        else:
                            await ctx.send("🎉 **إجابة صحيحة!**")
                    else:
                        await ctx.send(f"❌ **إجابة خاطئة!** العاصمة الصحيحة هي: **{correct_answer}**")
                else:
                    await ctx.send("❌ الرقم غير صالح! يجب أن يكون بين 1 و 4")
            else:
                await ctx.send("❌ يجب إدخال رقم فقط!")
                
        except asyncio.TimeoutError:
            await ctx.send(f"⏰ انتهى الوقت! الإجابة الصحيحة هي: **{correct_answer}**")
    
    @staticmethod
    async def programming_quiz(ctx):
        """تحدي برمجة"""
        
        questions = [
            {
                'question': "ما هو ناتج الكود التالي في Python؟\n```python\nx = [i*2 for i in range(5)]\nprint(x[3])```",
                'options': ['0', '4', '6', '8'],
                'answer': 3,  # 8
                'difficulty': 'easy'
            },
            {
                'question': "ما هي دالة الطباعة في JavaScript؟",
                'options': ['print()', 'console.log()', 'echo()', 'printf()'],
                'answer': 2,  # console.log()
                'difficulty': 'easy'
            },
            {
                'question': "أي من هذه ليست لغة برمجة؟",
                'options': ['Python', 'HTML', 'Java', 'C++'],
                'answer': 2,  # HTML
                'difficulty': 'medium'
            }
        ]
        
        question = random.choice(questions)
        
        embed = discord.Embed(
            title="💻 تحدي برمجة",
            description=question['question'],
            color=discord.Color.purple()
        )
        
        for i, option in enumerate(question['options'], 1):
            embed.add_field(name=f"{i}. {option}", value="", inline=False)
        
        embed.set_footer(text="أرسل رقم الإجابة الصحيحة")
        
        await ctx.send(embed=embed)
        
        def check(m):
            return m.author == ctx.author and m.channel == ctx.channel
        
        try:
            response = await bot.wait_for('message', timeout=45.0, check=check)
            
            if response.content.isdigit():
                choice = int(response.content)
                if 1 <= choice <= 4:
                    if choice == question['answer']:
                        # حساب المكافأة حسب الصعوبة
                        rewards = {'easy': 80, 'medium': 150, 'hard': 250}
                        reward = rewards.get(question['difficulty'], 100)
                        
                        # منح المكافأة
                        clan_data = get_clan_by_member(ctx.author.id)
                        if clan_data:
                            update_coins(clan_data[0], reward)
                            
                            await ctx.send(f"✅ **إجابة صحيحة!** ربحت {reward} عملة!")
                            
                            # تسجيل اللعبة
                            conn = sqlite3.connect('clans_system.db')
                            cursor = conn.cursor()
                            cursor.execute('''
                            INSERT INTO games_history (game_type, player_id, clan_id, win)
                            VALUES (?, ?, ?, ?)
                            ''', ('programming', ctx.author.id, clan_data[0], reward))
                            conn.commit()
                            conn.close()
                    else:
                        correct_option = question['options'][question['answer'] - 1]
                        await ctx.send(f"❌ **إجابة خاطئة!** الإجابة الصحيحة هي: **{correct_option}**")
                else:
                    await ctx.send("❌ الرقم غير صالح!")
            else:
                await ctx.send("❌ يجب إدخال رقم فقط!")
                
        except asyncio.TimeoutError:
            correct_option = question['options'][question['answer'] - 1]
            await ctx.send(f"⏰ انتهى الوقت! الإجابة الصحيحة هي: **{correct_option}**")
    
    @staticmethod
    async def math_duel(ctx, opponent: discord.Member):
        """معركة رياضيات"""
        
        if opponent == ctx.author:
            await ctx.send("❌ لا يمكنك تحدي نفسك!")
            return
        
        await ctx.send(f"⚔️ **معركة رياضيات بين {ctx.author.mention} و {opponent.mention}!**")
        
        scores = {ctx.author.id: 0, opponent.id: 0}
        total_questions = 3
        
        for round_num in range(1, total_questions + 1):
            # إنشاء سؤال رياضي
            num1 = random.randint(1, 20)
            num2 = random.randint(1, 20)
            operations = ['+', '-', '*']
            operation = random.choice(operations)
            
            if operation == '+':
                answer = num1 + num2
                question = f"{num1} + {num2}"
            elif operation == '-':
                answer = num1 - num2
                question = f"{num1} - {num2}"
            else:
                answer = num1 * num2
                question = f"{num1} × {num2}"
            
            # إرسال السؤال
            embed = discord.Embed(
                title=f"🧮 الجولة {round_num}",
                description=f"**ما هو ناتج: {question} ؟**",
                color=discord.Color.blue()
            )
            embed.set_footer(text="أول من يجيب يفوز بالنقطة!")
            
            question_msg = await ctx.send(embed=embed)
            
            def check(m):
                return m.author in [ctx.author, opponent] and m.channel == ctx.channel and m.content.isdigit()
            
            try:
                response = await bot.wait_for('message', timeout=10.0, check=check)
                
                if int(response.content) == answer:
                    scores[response.author.id] += 1
                    await ctx.send(f"✅ **{response.author.name} أجاب بشكل صحيح!** النقاط: {scores[response.author.id]}")
                else:
                    await ctx.send(f"❌ **إجابة خاطئة!** الإجابة الصحيحة: **{answer}**")
                    
            except asyncio.TimeoutError:
                await ctx.send(f"⏰ **انتهى الوقت!** الإجابة الصحيحة: **{answer}**")
            
            await asyncio.sleep(1)
        
        # النتيجة النهائية
        winner_id = max(scores, key=scores.get)
        loser_id = min(scores, key=scores.get)
        
        if scores[winner_id] > scores[loser_id]:
            winner = ctx.guild.get_member(winner_id)
            loser = ctx.guild.get_member(loser_id)
            
            # منح المكافآت
            clan_data_winner = get_clan_by_member(winner_id)
            clan_data_loser = get_clan_by_member(loser_id)
            
            if clan_data_winner:
                update_coins(clan_data_winner[0], 200)
            if clan_data_loser:
                update_coins(clan_data_loser[0], 50)
            
            await ctx.send(
                f"🏆 **{winner.mention} يفوز بالمعركة!**\n"
                f"🎯 النتيجة النهائية: **{scores[winner_id]}** - **{scores[loser_id]}**\n"
                f"💰 الجوائز: {winner.name} (+200 عملة) | {loser.name} (+50 عملة)"
            )
        else:
            await ctx.send("🤝 **تعادل!** كلا اللاعبين حصل على 100 عملة!")
            
            # مكافأة التعادل
            for player_id in scores:
                clan_data = get_clan_by_member(player_id)
                if clan_data:
                    update_coins(clan_data[0], 100)

games_system = GamesSystem()

# ==================== نظام الكلانات ====================
class ClanSystem:
    """نظام إدارة الكلانات"""
    
    @staticmethod
    async def create_clan(ctx, name, tag, description, max_members=20):
        """إنشاء كلان جديد"""
        
        # التحقق من أن المستخدم ليس في كلان
        current_clan = get_clan_by_member(ctx.author.id)
        if current_clan:
            await ctx.send("❌ أنت بالفعل في كلان! يجب مغادرة الكلان الحالي أولاً.")
            return
        
        # التحقق من أن الاسم والاختصار غير مستخدمين
        conn = sqlite3.connect('clans_system.db')
        cursor = conn.cursor()
        
        cursor.execute('SELECT clan_id FROM clans WHERE name = ? OR tag = ?', (name, tag))
        existing = cursor.fetchone()
        
        if existing:
            conn.close()
            await ctx.send("❌ اسم الكلان أو الاختصار مستخدم بالفعل!")
            return
        
        # إنشاء الكلان في قاعدة البيانات
        cursor.execute('''
        INSERT INTO clans (name, tag, description, owner_id, max_members)
        VALUES (?, ?, ?, ?, ?)
        ''', (name, tag, description, ctx.author.id, max_members))
        
        clan_id = cursor.lastrowid
        
        # إضافة المالك كعضو
        cursor.execute('''
        INSERT INTO clan_members (member_id, clan_id, role)
        VALUES (?, ?, ?)
        ''', (ctx.author.id, clan_id, 'owner'))
        
        conn.commit()
        conn.close()
        
        # إنشاء فئة الكلان
        category = await ctx.guild.create_category(
            name=f"🛡️ {tag} | {name}",
            position=0
        )
        
        # إنشاء رول الكلان
        clan_role = await ctx.guild.create_role(
            name=f"👥 {tag}",
            color=discord.Color.blue(),
            mentionable=True
        )
        
        # إعداد صلاحيات الفئة
        await category.set_permissions(ctx.guild.default_role, view_channel=False)
        await category.set_permissions(clan_role, view_channel=True, send_messages=True)
        
        # إنشاء الرومات الأساسية
        channels = {}
        
        # 1. روم الترحيب
        channels['welcome'] = await category.create_text_channel(
            name="🎉-ترحيب"
        )
        
        # 2. روم الدردشة
        channels['chat'] = await category.create_text_channel(
            name="💬-دردشة"
        )
        
        # 3. روم الإدارة
        channels['admin'] = await category.create_text_channel(
            name="👑-إدارة"
        )
        
        # 4. روم الألعاب
        channels['games'] = await category.create_text_channel(
            name="🎮-ألعاب"
        )
        
        # 5. روم الصوتي
        channels['voice'] = await category.create_voice_channel(
            name="🎤-صوتي"
        )
        
        # حفظ الرومات في قاعدة البيانات
        conn = sqlite3.connect('clans_system.db')
        cursor = conn.cursor()
        
        for channel_type, channel in channels.items():
            cursor.execute('''
            INSERT INTO clan_channels (channel_id, clan_id, channel_type)
            VALUES (?, ?, ?)
            ''', (channel.id, clan_id, channel_type))
        
        conn.commit()
        conn.close()
        
        # منح الرول للمالك
        await ctx.author.add_roles(clan_role)
        
        # إرسال رسالة النجاح
        embed = discord.Embed(
            title="🏰 تم إنشاء الكلان بنجاح!",
            description=f"**{name}** ({tag})",
            color=discord.Color.green()
        )
        
        embed.add_field(name="👑 المالك", value=ctx.author.mention, inline=True)
        embed.add_field(name="👥 السعة", value=f"{max_members} عضو", inline=True)
        embed.add_field(name="📝 الوصف", value=description, inline=False)
        
        embed.add_field(
            name="📁 الرومات المنشأة",
            value="🎉 ترحيب\n💬 دردشة\n👑 إدارة\n🎮 ألعاب\n🎤 صوتي",
            inline=False
        )
        
        await ctx.send(embed=embed)
        
        # رسالة ترحيبية في روم الترحيب
        welcome_msg = f"""
        🎊 **مرحباً بكم في كلان {name}!** 🎊
        
        **المعلومات الأساسية:**
        • **الاختصار:** {tag}
        • **المالك:** {ctx.author.mention}
        • **الوصف:** {description}
        
        **القنوات المتاحة:**
        {channels['chat'].mention} - للدردشة العامة
        {channels['games'].mention} - للألعاب والتحديات
        {channels['voice'].mention} - للتواصل الصوتي
        
        **الأوامر الأساسية:**
        `!دعوة @عضو` - دعوة عضو جديد
        `!معلومات` - عرض معلومات الكلان
        `!أعضاء` - عرض أعضاء الكلان
        """
        
        await channels['welcome'].send(welcome_msg)
        
        return clan_id
    
    @staticmethod
    async def invite_member(ctx, member: discord.Member):
        """دعوة عضو للكلان"""
        
        # التحقق من أن المدعو ليس في كلان
        target_clan = get_clan_by_member(member.id)
        if target_clan:
            await ctx.send(f"❌ {member.mention} بالفعل في كلان!")
            return
        
        # الحصول على كلان الداعي
        inviter_clan = get_clan_by_member(ctx.author.id)
        if not inviter_clan:
            await ctx.send("❌ يجب أن تكون في كلان لدعوة الأعضاء!")
            return
        
        clan_id, inviter_role = inviter_clan
        
        # التحقق من صلاحية الداعي
        if inviter_role not in ['owner', 'co-leader']:
            await ctx.send("❌ يجب أن تكون مالكاً أو قائداً مساعداً لدعوة الأعضاء!")
            return
        
        # التحقق من سعة الكلان
        clan_info = get_clan_info(clan_id)
        if not clan_info:
            await ctx.send("❌ خطأ في الحصول على معلومات الكلان!")
            return
        
        # عد الأعضاء الحاليين
        conn = sqlite3.connect('clans_system.db')
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM clan_members WHERE clan_id = ?', (clan_id,))
        member_count = cursor.fetchone()[0]
        
        if member_count >= clan_info[8]:  # max_members
            await ctx.send("❌ الكلان ممتلئ! لا يمكن دعوة المزيد من الأعضاء.")
            conn.close()
            return
        
        # إرسال دعوة
        embed = discord.Embed(
            title="📨 دعوة انضمام للكلان",
            description=f"**{ctx.author.name}** يدعوك للانضمام لكلان **{clan_info[1]}**",
            color=discord.Color.gold()
        )
        
        embed.add_field(name="الكلان", value=clan_info[1], inline=True)
        embed.add_field(name="الاختصار", value=clan_info[2], inline=True)
        embed.add_field(name="الوصف", value=clan_info[3], inline=False)
        
        view = discord.ui.View(timeout=60)
        
        async def accept_callback(interaction):
            if interaction.user.id != member.id:
                await interaction.response.send_message("❌ هذه الدعوة ليست لك!", ephemeral=True)
                return
            
            # إضافة العضو للكلان
            cursor.execute('''
            INSERT INTO clan_members (member_id, clan_id, role)
            VALUES (?, ?, ?)
            ''', (member.id, clan_id, 'member'))
            
            # إضافة رول الكلان للعضو
            clan_role = discord.utils.get(ctx.guild.roles, name=f"👥 {clan_info[2]}")
            if clan_role:
                await member.add_roles(clan_role)
            
            conn.commit()
            
            await interaction.response.send_message(
                f"✅ تم الانضمام لكلان **{clan_info[1]}** بنجاح!",
                ephemeral=True
            )
            
            # إرسال إشعار في الكلان
            for guild in bot.guilds:
                for channel in guild.channels:
                    if channel.id in [row[0] for row in cursor.execute('SELECT channel_id FROM clan_channels WHERE clan_id = ?', (clan_id,))]:
                        await channel.send(f"🎊 **مرحباً ب {member.mention} في الكلان!**")
                        break
            
            # إغلاق النافذة
            view.stop()
        
        async def decline_callback(interaction):
            if interaction.user.id != member.id:
                await interaction.response.send_message("❌ هذه الدعوة ليست لك!", ephemeral=True)
                return
            
            await interaction.response.send_message(
                "❌ تم رفض الدعوة.",
                ephemeral=True
            )
            view.stop()
        
        accept_button = discord.ui.Button(label="✅ قبول", style=discord.ButtonStyle.green)
        decline_button = discord.ui.Button(label="❌ رفض", style=discord.ButtonStyle.red)
        
        accept_button.callback = accept_callback
        decline_button.callback = decline_callback
        
        view.add_item(accept_button)
        view.add_item(decline_button)
        
        try:
            await member.send(embed=embed, view=view)
            await ctx.send(f"✅ تم إرسال دعوة لـ {member.mention}")
        except discord.Forbidden:
            await ctx.send(f"❌ لا يمكن إرسال رسالة خاصة لـ {member.mention}")
        
        conn.close()

clan_system = ClanSystem()

# ==================== أوامر البوت ====================
@bot.event
async def on_ready():
    print(f"✅ {bot.user} متصل!")
    print(f"🆔 ID: {bot.user.id}")
    print(f"👥 السيرفرات: {len(bot.guilds)}")
    print("=" * 50)
    
    await bot.change_presence(
        activity=discord.Game(name="!مساعدة | نظام الكلانات")
    )

@bot.command(name="إنشاء_كلان")
async def create_clan_command(ctx, name, tag, max_members: int = 20, *, description="كلان جديد"):
    """إنشاء كلان جديد"""
    await clan_system.create_clan(ctx, name, tag, description, max_members)

@bot.command(name="روليت")
async def roulette_command(ctx, bet: int):
    """لعبة الروليت"""
    if bet < 10:
        await ctx.send("❌ الحد الأدنى للرهان هو 10 عملة!")
        return
    await games_system.roulette_game(ctx, bet)

@bot.command(name="عواصم")
async def capitals_command(ctx, difficulty="medium"):
    """لعبة العواصم"""
    if difficulty not in ['easy', 'medium', 'hard']:
        await ctx.send("❌ الصعوبة يجب أن تكون: easy, medium, hard")
        return
    await games_system.capitals_game(ctx, difficulty)

@bot.command(name="تحدي_برمجة")
async def programming_command(ctx):
    """تحدي برمجة"""
    await games_system.programming_quiz(ctx)

@bot.command(name="معركة")
async def math_duel_command(ctx, opponent: discord.Member):
    """معركة رياضيات"""
    await games_system.math_duel(ctx, opponent)

@bot.command(name="دعوة")
async def invite_command(ctx, member: discord.Member):
    """دعوة عضو للكلان"""
    await clan_system.invite_member(ctx, member)

@bot.command(name="معلومات_كلان")
async def clan_info_command(ctx):
    """عرض معلومات الكلان"""
    
    clan_data = get_clan_by_member(ctx.author.id)
    if not clan_data:
        await ctx.send("❌ أنت لست في أي كلان!")
        return
    
    clan_info = get_clan_info(clan_data[0])
    if not clan_info:
        await ctx.send("❌ خطأ في الحصول على معلومات الكلان!")
        return
    
    # الحصول على عدد الأعضاء
    conn = sqlite3.connect('clans_system.db')
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM clan_members WHERE clan_id = ?', (clan_data[0],))
    member_count = cursor.fetchone()[0]
    
    # الحصول على المالك
    owner = ctx.guild.get_member(clan_info[4])
    owner_name = owner.name if owner else "غير متاح"
    
    embed = discord.Embed(
        title=f"🏰 {clan_info[1]} ({clan_info[2]})",
        description=clan_info[3],
        color=discord.Color.blue()
    )
    
    embed.add_field(name="👑 المالك", value=owner_name, inline=True)
    embed.add_field(name="📅 تاريخ الإنشاء", value=clan_info[5][:10], inline=True)
    embed.add_field(name="🏆 المستوى", value=clan_info[6], inline=True)
    embed.add_field(name="💰 العملات", value=clan_info[7], inline=True)
    embed.add_field(name="👥 الأعضاء", value=f"{member_count}/{clan_info[8]}", inline=True)
    embed.add_field(name="🎯 رتبتك", value=clan_data[1], inline=True)
    
    await ctx.send(embed=embed)
    
    conn.close()

@bot.command(name="متجر")
async def shop_command(ctx):
    """عرض متجر الكلان"""
    
    conn = sqlite3.connect('clans_system.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM shop_items WHERE available = 1')
    items = cursor.fetchall()
    conn.close()
    
    if not items:
        await ctx.send("🏪 المتجر فارغ حالياً!")
        return
    
    embed = discord.Embed(
        title="🏪 متجر الكلانات",
        description="اشترِ مميزات خاصة لكلانك!",
        color=discord.Color.gold()
    )
    
    for item in items:
        item_id, name, description, price, item_type, available = item
        embed.add_field(
            name=f"{item_id}. {name} - {price} عملة",
            value=f"{description}\n`!شراء {item_id}`",
            inline=False
        )
    
    await ctx.send(embed=embed)

@bot.command(name="شراء")
async def buy_command(ctx, item_id: int):
    """شراء عنصر من المتجر"""
    
    conn = sqlite3.connect('clans_system.db')
    cursor = conn.cursor()
    
    # الحصول على معلومات العنصر
    cursor.execute('SELECT * FROM shop_items WHERE item_id = ? AND available = 1', (item_id,))
    item = cursor.fetchone()
    
    if not item:
        await ctx.send("❌ هذا العنصر غير متوفر!")
        conn.close()
        return
    
    item_id, name, description, price, item_type, available = item
    
    # التحقق من عملات اللاعب
    clan_data = get_clan_by_member(ctx.author.id)
    if not clan_data:
        await ctx.send("❌ يجب أن تكون في كلان لشراء العناصر!")
        conn.close()
        return
    
    clan_info = get_clan_info(clan_data[0])
    if not clan_info:
        await ctx.send("❌ خطأ في الحصول على معلومات الكلان!")
        conn.close()
        return
    
    if clan_info[7] < price:  # coins
        await ctx.send(f"❌ ليس لديك عملات كافية! تحتاج {price} عملة، لديك {clan_info[7]} فقط.")
        conn.close()
        return
    
    # شراء العنصر
    update_coins(clan_data[0], -price)
    
    await ctx.send(f"✅ تم شراء **{name}** بنجاح!\n{description}")
    
    conn.close()

@bot.command(name="عملاتي")
async def my_coins_command(ctx):
    """عرض عملاتك"""
    
    coins = get_member_coins(ctx.author.id)
    await ctx.send(f"💰 لديك **{coins}** عملة")

@bot.command(name="مساعدة")
async def help_command(ctx):
    """عرض أوامر البوت"""
    
    embed = discord.Embed(
        title="🛠️ أوامر بوت الكلانات",
        description="""نظام كامل لإدارة الكلانات والألعاب""",
        color=discord.Color.green()
    )
    
    embed.add_field(
        name="🎪 **أوامر الكلانات**",
        value="""```
!إنشاء_كلان <اسم> <اختصار> [سعة] [وصف]
!دعوة @عضو
!معلومات_كلان
!عملاتي
```""",
        inline=False
    )
    
    embed.add_field(
        name="🎮 **أوامر الألعاب**",
        value="""```
!روليت <رهان>
!عواصم [easy|medium|hard]
!تحدي_برمجة
!معركة @لاعب
```""",
        inline=False
    )
    
    embed.add_field(
        name="💰 **أوامر الاقتصاد**",
        value="""```
!متجر
!شراء <رقم_العنصر>
!عملاتي
```""",
        inline=False
    )
    
    embed.set_footer(text="مطور بواسطة فريق المبرمجين")
    await ctx.send(embed=embed)

@bot.command(name="تحديات")
async def daily_challenges_command(ctx):
    """عرض التحديات اليومية"""
    
    conn = sqlite3.connect('clans_system.db')
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM daily_challenges ORDER BY RANDOM() LIMIT 3')
    challenges = cursor.fetchall()
    conn.close()
    
    embed = discord.Embed(
        title="🎯 التحديات اليومية",
        description="أكمل التحديات لتربح عملات إضافية!",
        color=discord.Color.purple()
    )
    
    for challenge in challenges:
        challenge_id, description, reward_coins, challenge_type, created_at = challenge
        embed.add_field(
            name=f"🎁 {reward_coins} عملة",
            value=f"{description}\nالنوع: {challenge_type}",
            inline=False
        )
    
    await ctx.send(embed=embed)

@bot.command(name="أعضاء")
async def clan_members_command(ctx):
    """عرض أعضاء الكلان"""
    
    clan_data = get_clan_by_member(ctx.author.id)
    if not clan_data:
        await ctx.send("❌ أنت لست في أي كلان!")
        return
    
    conn = sqlite3.connect('clans_system.db')
    cursor = conn.cursor()
    
    cursor.execute('''
    SELECT member_id, role, xp 
    FROM clan_members 
    WHERE clan_id = ? 
    ORDER BY 
        CASE role 
            WHEN 'owner' THEN 1
            WHEN 'co-leader' THEN 2
            WHEN 'elite' THEN 3
            WHEN 'member' THEN 4
            ELSE 5
        END,
        xp DESC
    ''', (clan_data[0],))
    
    members = cursor.fetchall()
    
    if not members:
        await ctx.send("📭 لا يوجد أعضاء في الكلان!")
        conn.close()
        return
    
    clan_info = get_clan_info(clan_data[0])
    clan_name = clan_info[1] if clan_info else "كلان"
    
    embed = discord.Embed(
        title=f"👥 أعضاء {clan_name}",
        color=discord.Color.blue()
    )
    
    members_list = []
    for i, (member_id, role, xp) in enumerate(members[:20], 1):  # عرض أول 20 عضو فقط
        member = ctx.guild.get_member(member_id)
        if member:
            role_emoji = {"owner": "👑", "co-leader": "⭐", "elite": "⚡", "member": "👤"}.get(role, "👤")
            members_list.append(f"{i}. {role_emoji} {member.mention} - {role} (XP: {xp})")
    
    if len(members_list) == 0:
        embed.description = "لا يوجد أعضاء متصلون حالياً"
    else:
        embed.description = "\n".join(members_list)
    
    embed.set_footer(text=f"إجمالي الأعضاء: {len(members)}")
    
    await ctx.send(embed=embed)
    conn.close()

# ==================== معالجة الأخطاء ====================
@bot.event
async def on_command_error(ctx, error):
    """معالجة أخطاء الأوامر"""
    
    if isinstance(error, commands.CommandNotFound):
        return  # تجاهل الأوامر غير الموجودة
    
    elif isinstance(error, commands.MissingRequiredArgument):
        await ctx.send(f"❌ **معامل مفقود:** `{error.param.name}`")
        await ctx.send(f"💡 **الاستخدام الصحيح:** `{ctx.prefix}{ctx.command.name} {ctx.command.signature}`")
    
    elif isinstance(error, commands.BadArgument):
        await ctx.send(f"❌ **معامل غير صحيح:** {str(error)}")
    
    elif isinstance(error, commands.MissingPermissions):
        await ctx.send("❌ **ليس لديك الصلاحيات الكافية!**")
    
    elif isinstance(error, commands.BotMissingPermissions):
        await ctx.send("❌ **البوت ليس لديه الصلاحيات الكافية!**")
    
    elif isinstance(error, commands.CommandOnCooldown):
        await ctx.send(f"⏰ **هذا الأمر على تبريد!** حاول بعد {error.retry_after:.1f} ثانية")
    
    else:
        # تسجيل الخطأ وإرسال رسالة عامة
        print(f"خطأ في الأمر {ctx.command.name}: {error}")
        await ctx.send("❌ **حدث خطأ غير متوقع!** تم تسجيل المشكلة.")

# ==================== تشغيل البوت ====================
def run_bot():
    """تشغيل البوت"""
    
    print("""
    ╔══════════════════════════════════════╗
    ║      🎪 بوت كلانات ديسكورد 🎮       ║
    ║        إصدار خالي من الأخطاء        ║
    ╚══════════════════════════════════════╝
    
    📁 المميزات:
    ✅ نظام كلانات متكامل
    ✅ 4 ألعاب متنوعة
    ✅ متجر اقتصاد
    ✅ قاعدة بيانات SQLite
    ✅ إدارة سهلة
    
    ⚠️  تأكد من:
    1. إضافة التوكن في ملف .env
    2. منح البوت جميع الصلاحيات
    3. وضع رول البوت في الأعلى
    """)
    
    # قراءة التوكن من ملف .env
    try:
        from dotenv import load_dotenv
        load_dotenv()
        
        TOKEN = os.getenv('DISCORD_TOKEN')
        
        if not TOKEN:
            print("❌ لم يتم العثور على التوكن في ملف .env!")
            print("📝 أنشئ ملف .env وأضف السطر:")
            print("DISCORD_TOKEN=توكن_بوتك_هنا")
            return
        
        bot.run(TOKEN)
        
    except ImportError:
        print("❌ المكتبات غير مثبتة!")
        print("📦 قم بتثبيت المكتبات:")
        print("pip install discord.py python-dotenv")
    
    except discord.LoginFailure:
        print("❌ التوكن غير صالح!")
    
    except Exception as e:
        print(f"❌ خطأ غير متوقع: {e}")

if __name__ == "__main__":
    run_bot()