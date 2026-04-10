from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
from django.utils.timezone import now
from decimal import Decimal
from .models import (
    UserProfile, StaffProfile, FoodItem, Order, 
    OrderItem, Feedback, Transaction
)


# ==================== HOME PAGE ====================
from django.shortcuts import render
from .models import FoodItem, Feedback

def home(request):
    menu_items = FoodItem.objects.all()[:8]  # Fetch top 8 or all items
    feedbacks = Feedback.objects.all().order_by('-created_at')  # Latest first
    
    return render(request, "home.html", {
        "menu_items": menu_items,
        "feedbacks": feedbacks
    })
# ==================== ADMIN LOGIN ====================
def admin_login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_superuser:
            login(request, user)
            return redirect("admin_dashboard")
        else:
            messages.error(request, "Invalid admin credentials")
    return render(request, "home.html")


# ==================== ADMIN DASHBOARD ====================
from django.db.models import Sum
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from .models import StaffProfile, FoodItem, Order, Feedback

@login_required
def admin_dashboard(request):
    if not request.user.is_superuser:
        return redirect("home")
    
    staff_list = StaffProfile.objects.all()
    food_list = FoodItem.objects.all()
    orders = Order.objects.all().order_by('-created_at')
    feedbacks = Feedback.objects.all().order_by('-created_at')
    
    # Calculate total amount earned from completed orders
    total_earned = orders.filter(status='Completed').aggregate(total=Sum('total_amount'))['total'] or 0

    # Optional: Today's revenue
    from django.utils import timezone
    today = timezone.now().date()
    today_earned = orders.filter(status='Completed', created_at__date=today).aggregate(total=Sum('total_amount'))['total'] or 0

    return render(request, 'admin_dashboard.html', {
        'staff_list': staff_list,
        'food_list': food_list,
        'orders': orders,
        'feedbacks': feedbacks,
        'total_earned': total_earned,
        'today_earned': today_earned
    })

# ==================== ADD STAFF ====================
@login_required
def add_staff(request):
    if request.method == "POST" and request.user.is_superuser:
        username = request.POST.get('username')
        password = request.POST.get('password')
        mobile = request.POST.get('mobile')
        user = User.objects.create_user(username=username, password=password)
        StaffProfile.objects.create(user=user, mobile=mobile)
    return redirect('admin_dashboard')


# ==================== DELETE STAFF ====================
@login_required
def delete_staff(request, id):
    if request.method == "POST" and request.user.is_superuser:
        staff = get_object_or_404(StaffProfile, id=id)
        staff.user.delete()
    return redirect('admin_dashboard')


# ==================== ADD FOOD ====================
@login_required
def add_food(request):
    if request.method == "POST" and request.user.is_superuser:
        name = request.POST.get('name')
        category = request.POST.get('category')
        price = request.POST.get('price')
        stock = request.POST.get('stock')
        description = request.POST.get('description')
        image = request.FILES.get('image')
        FoodItem.objects.create(
            name=name, category=category, price=price,
            stock=stock, description=description, image=image
        )
    return redirect('admin_dashboard')


# ==================== DELETE FOOD ====================
@login_required
def delete_food(request, id):
    if request.user.is_superuser:
        food = get_object_or_404(FoodItem, id=id)
        food.delete()
    return redirect('admin_dashboard')


# ==================== STAFF LOGIN ====================
def staff_login_view(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            try:
                staff = StaffProfile.objects.get(user=user)
                if staff.status != "Active":
                    messages.error(request, "Your account is not active")
                    return redirect("home")
                login(request, user)
                return redirect("staff_dashboard")
            except StaffProfile.DoesNotExist:
                messages.error(request, "You are not authorized as staff")
        else:
            messages.error(request, "Invalid username or password")
    return redirect("home")


# ==================== STAFF DASHBOARD ====================
@login_required
def staff_dashboard(request):
    if not hasattr(request.user, 'staffprofile'):
        return redirect("home")
    
    orders = Order.objects.all().order_by('-created_at')

    pending_orders = orders.filter(status="Pending")
    preparing_orders = orders.filter(status="Preparing")
    completed_orders = orders.filter(status="Completed")
    rejected_orders = orders.filter(status="Rejected")

    # ✅ FIX: Active orders (for approval)
    active_orders = orders.filter(status__in=["Pending", "Preparing"])

    food_items = FoodItem.objects.all()
    history_orders = orders.filter(status__in=["Completed", "Rejected"])

    context = {
        "pending_count": pending_orders.count(),
        "preparing_count": preparing_orders.count(),
        "completed_count": completed_orders.count(),
        "rejected_count": rejected_orders.count(),

        "active_orders": active_orders,   # ✅ IMPORTANT
        "completed_orders": completed_orders,  # for history section
        "food_items": food_items,
        "history_orders": history_orders,
    }

    return render(request, "staff_dashboard.html", context)


# ==================== STAFF: ACCEPT ORDER ====================
@login_required
def accept_order(request, id):
    order = get_object_or_404(Order, id=id)
    if request.method == "POST" and order.status == "Pending":
        estimation = request.POST.get("estimation")
        order.status = "Preparing"
        order.estimation_time = estimation
        order.save()
        messages.success(request, f"Order #{id} accepted!")
    return redirect("staff_dashboard")


# ==================== STAFF: REJECT ORDER ====================
@login_required
def reject_order(request, id):
    order = get_object_or_404(Order, id=id)
    if order.status == "Pending":
        order.status = "Rejected"
        order.save()
        messages.success(request, f"Order #{id} rejected")
    return redirect("staff_dashboard")


# ==================== STAFF: MARK AS PREPARED ====================
@login_required
def prepare_order(request, id):
    order = get_object_or_404(Order, id=id)
    if order.status == "Preparing":
        order.status = "Completed"
        order.completed_at = now()
        order.save()
        messages.success(request, f"Order #{id} marked as prepared!")
    return redirect("staff_dashboard")


# ==================== STAFF: UPDATE STOCK ====================
@login_required
def update_stock(request, id):
    item = get_object_or_404(FoodItem, id=id)
    if request.method == "POST":
        qty = int(request.POST.get("quantity"))
        item.stock += qty
        item.save()
        messages.success(request, f"Stock updated for {item.name}")
    return redirect("staff_dashboard")


# ==================== USER REGISTER ====================
def register_user(request):
    if request.method == "POST":
        full_name = request.POST.get("full_name", "").strip()
        username = request.POST.get("username", "").strip()
        email = request.POST.get("email", "").strip()
        mobile = request.POST.get("mobile", "").strip()
        password = request.POST.get("password", "").strip()

        if not all([full_name, username, email, mobile, password]):
            messages.error(request, "All fields are required")
            return redirect(request.META.get('HTTP_REFERER', '/'))

        if not email.endswith("@gmail.com"):
            messages.error(request, "Email must end with @gmail.com")
            return redirect(request.META.get('HTTP_REFERER', '/'))

        if len(mobile) != 10 or not mobile.isdigit():
            messages.error(request, "Mobile must be exactly 10 digits")
            return redirect(request.META.get('HTTP_REFERER', '/'))

        if User.objects.filter(username=username).exists():
            messages.error(request, "Username already exists")
            return redirect(request.META.get('HTTP_REFERER', '/'))

        if User.objects.filter(email=email).exists():
            messages.error(request, "Email already registered")
            return redirect(request.META.get('HTTP_REFERER', '/'))

        user = User.objects.create_user(username=username, email=email, password=password)
        UserProfile.objects.create(user=user, full_name=full_name, mobile=mobile, wallet_balance=0)
        login(request, user)
        messages.success(request, "Account created successfully!")
        return redirect("user_dashboard")

    return redirect("home")


# ==================== USER LOGIN ====================
def user_login(request):
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "").strip()
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, "Login successful!")
            return redirect("user_dashboard")
        else:
            messages.error(request, "Invalid username or password")
            return redirect(request.META.get('HTTP_REFERER', '/'))
    return redirect("home")


# ==================== USER DASHBOARD ====================
from django.contrib.auth.decorators import login_required

@login_required
def user_dashboard(request):
    try:
        profile = UserProfile.objects.get(user=request.user)
    except UserProfile.DoesNotExist:
        profile = None
    
    food_items = FoodItem.objects.filter(stock__gt=0)
    user_orders = Order.objects.filter(user=request.user).order_by('-created_at')

    # Active orders: not Completed or Rejected
    active_orders = user_orders.exclude(status__in=['Completed', 'Rejected'])[:10]

    # Previous orders: Completed or Rejected
    previous_orders = user_orders.filter(status__in=['Completed', 'Rejected'])[:5]

    # Get feedback given order IDs
    feedback_given_ids = Feedback.objects.filter(user=request.user).values_list('order_id', flat=True)
    
    # Get wallet balance
    wallet_balance = profile.wallet_balance if profile else 0
    
    # Get transactions
    transactions = Transaction.objects.filter(user=request.user).order_by('-created_at')[:10]

    # Cart count
    cart = request.session.get('cart', {})
    cart_count = sum(cart.values())

    context = {
        'user': request.user,
        'profile': profile,
        'food_items': food_items,
        'active_orders': active_orders,
        'previous_orders': previous_orders,
        'feedback_given_ids': list(feedback_given_ids),
        'wallet_balance': wallet_balance,
        'transactions': transactions,
        'cart_count': cart_count,
        'orders': user_orders,
    }

    return render(request, 'user_dashboard.html', context)


# ==================== PLACE ORDER ====================
@login_required
def place_order(request):
    if request.method == 'POST':
        payment_method = request.POST.get('payment_method', 'cod')
        
        # Get cart items from session
        cart = request.session.get('cart', {})
        
        if not cart:
            messages.error(request, "Your cart is empty!")
            return redirect('user_dashboard')
        
        total_amount = Decimal('0.00')
        order_items_list = []
        
        for food_id, quantity in cart.items():
            try:
                food = FoodItem.objects.get(id=int(food_id))
                if food.stock < quantity:
                    messages.error(request, f"Sorry, {food.name} is out of stock")
                    return redirect('user_dashboard')
                
                item_total = food.price * quantity
                total_amount += item_total
                order_items_list.append({'food': food, 'quantity': quantity})
            except FoodItem.DoesNotExist:
                continue
        
        # Check wallet payment
        profile = UserProfile.objects.get(user=request.user)
        if payment_method == 'wallet' and profile.wallet_balance < total_amount:
            messages.error(request, "Insufficient wallet balance!")
            return redirect('user_dashboard')
        
        # Create order
        order = Order.objects.create(
            user=request.user,
            total_amount=total_amount,
            status='Pending',
            payment_method=payment_method,
            paid_via_wallet=(payment_method == 'wallet')
        )
        
        # Create order items and reduce stock
        for item in order_items_list:
            OrderItem.objects.create(
                order=order,
                food=item['food'],
                quantity=item['quantity']
            )
            item['food'].stock -= item['quantity']
            item['food'].save()
        
        # Process wallet payment
        if payment_method == 'wallet':
            profile.wallet_balance -= total_amount
            profile.save()
            
            Transaction.objects.create(
                user=request.user,
                amount=total_amount,
                transaction_type='debit',
                payment_method='Wallet',
                order=order,
                status='completed'
            )
        
        # Clear cart
        request.session['cart'] = {}
        
        messages.success(request, f"Order #{order.id} placed successfully! Waiting for staff confirmation.")
        return redirect('user_dashboard')
    
    return redirect('user_dashboard')


# ==================== ADD TO CART ====================
@login_required
def add_to_cart(request, food_id):
    cart = request.session.get('cart', {})
    food_id_str = str(food_id)
    
    if food_id_str in cart:
        cart[food_id_str] += 1
    else:
        cart[food_id_str] = 1
    
    request.session['cart'] = cart
    messages.success(request, "Item added to cart!")
    return redirect('user_dashboard')


# ==================== UPDATE CART ====================
@login_required
def update_cart(request):
    if request.method == 'POST':
        food_id = request.POST.get('food_id')
        action = request.POST.get('action')
        cart = request.session.get('cart', {})
        
        if action == 'increase':
            cart[str(food_id)] = cart.get(str(food_id), 0) + 1
        elif action == 'decrease':
            if str(food_id) in cart:
                cart[str(food_id)] -= 1
                if cart[str(food_id)] <= 0:
                    del cart[str(food_id)]
        elif action == 'remove':
            if str(food_id) in cart:
                del cart[str(food_id)]
        
        request.session['cart'] = cart
        messages.success(request, "Cart updated!")
    
    return redirect('user_dashboard')


# ==================== CLEAR CART ====================
@login_required
def clear_cart(request):
    request.session['cart'] = {}
    messages.success(request, "Cart cleared!")
    return redirect('user_dashboard')


# ==================== ADD MONEY TO WALLET ====================
@login_required
def add_money(request):
    if request.method == 'POST':
        amount = Decimal(request.POST.get('amount', 0))
        payment_method = request.POST.get('payment_method', 'UPI')
        
        if amount <= 0:
            messages.error(request, "Amount must be greater than 0")
            return redirect('user_dashboard')
        
        profile = UserProfile.objects.get(user=request.user)
        profile.wallet_balance += amount
        profile.save()
        
        Transaction.objects.create(
            user=request.user,
            amount=amount,
            transaction_type='credit',
            payment_method=payment_method,
            status='completed'
        )
        
        messages.success(request, f"₹{amount} added successfully via {payment_method}!")
    
    return redirect('user_dashboard')


# ==================== SUBMIT FEEDBACK ====================
@login_required
def submit_feedback(request, order_id):
    if request.method == 'POST':
        rating = int(request.POST.get('rating', 0))
        comment = request.POST.get('comment', '').strip()
        
        if rating < 1 or rating > 5:
            messages.error(request, "Please select a valid rating")
            return redirect('user_dashboard')
        
        if not comment:
            messages.error(request, "Please provide feedback comment")
            return redirect('user_dashboard')
        
        try:
            order = Order.objects.get(id=order_id, user=request.user)
        except Order.DoesNotExist:
            messages.error(request, "Order not found")
            return redirect('user_dashboard')
        
        if order.status != 'Completed':
            messages.error(request, "Feedback can only be given for completed orders")
            return redirect('user_dashboard')
        
        if Feedback.objects.filter(user=request.user, order=order).exists():
            messages.error(request, "Feedback already submitted for this order")
            return redirect('user_dashboard')
        
        Feedback.objects.create(
            user=request.user,
            order=order,
            rating=rating,
            comment=comment
        )
        
        messages.success(request, "Thank you for your feedback!")
    
    return redirect('user_dashboard')


# ==================== LOGOUT ====================
def logout_view(request):
    logout(request)
    messages.success(request, "Logged out successfully")
    return redirect("home")