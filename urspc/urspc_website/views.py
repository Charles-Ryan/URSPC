from django.shortcuts import render, redirect, get_object_or_404
from .models import Category, Product, Service, AboutPage, ContactInfo, CustomerProfile, CartItem, Order
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group
from django.contrib import messages
from django.contrib.auth.views import LoginView
from .forms import CustomerSignUpForm, EmailAuthenticationForm, EditProfileForm, EditCustomerProfileForm, OptionalPasswordChangeForm
from django.urls import reverse_lazy
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth import views as auth_views

# Create your views here.
def base(request):
    return render(request, 'base.html')

def home(request):
    categories = Category.objects.all()
    featured_products = Product.objects.filter(is_featured=True)
    return render(request, 'home.html', {
        'categories': categories,
        'featured_products': featured_products
    })

def signup_view(request):
    if request.method == 'POST':
        form = CustomerSignUpForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.first_name = form.cleaned_data.get('first_name')
            user.last_name = form.cleaned_data.get('last_name')
            user.email = form.cleaned_data.get('email')
            user.save()

            # Save the phone number and address in the CustomerProfile model
            phone = form.cleaned_data.get('phone')
            address = form.cleaned_data.get('address')
            CustomerProfile.objects.create(user=user, phone=phone, address=address)

            # Assign the user to the "Customers" group
            customers_group, created = Group.objects.get_or_create(name='Customers')
            user.groups.add(customers_group)

            messages.success(request, 'Your account has been created successfully. You can now log in.')
            return redirect('login')
    else:
        form = CustomerSignUpForm()
    return render(request, 'signup.html', {'form': form})

class CustomerLoginView(LoginView):
    template_name = 'login.html'
    authentication_form = EmailAuthenticationForm

    def get_success_url(self):
        return reverse_lazy('home')

def shop(request):
    categories = Category.objects.all()
    selected_category = request.GET.get('category')  # Get the category ID from the GET request
    search_query = request.GET.get('search', '')  # Get the search query from the GET request

    # If no category is selected, set selected_category to None
    if selected_category == 'None' or not selected_category:
        selected_category = None

    # Start with all products and filter by category and search query
    products = Product.objects.all()

    # Filter by category if selected
    if selected_category:
        products = products.filter(category_id=selected_category)

    # Filter by search query if provided
    if search_query:
        products = products.filter(name__icontains=search_query)  # Case-insensitive search

    # Sort products based on user selection
    sort_by_price = request.GET.get('sort_by_price')
    if sort_by_price == 'low_to_high':
        products = products.order_by('price')
    elif sort_by_price == 'high_to_low':
        products = products.order_by('-price')

    return render(request, 'shop.html', {
        'products': products,
        'categories': categories,
        'selected_category': selected_category,
        'search_query': search_query,  # Pass the search query to the template
    })

def services(request):
    services = Service.objects.all()
    return render(request, 'services.html', {'services': services})

def about_view(request):
    about = AboutPage.objects.first()  # only 1 entry expected
    return render(request, 'about.html', {'about': about})

def contact(request):
    contact_info = ContactInfo.objects.first()  # Fetch the contact info from the database
    return render(request, 'contact.html', {'contact_info': contact_info})

@login_required
def profile_view(request):
    # Get or create the user's profile
    profile, created = CustomerProfile.objects.get_or_create(user=request.user)
    return render(request, 'profile.html', {
        'full_name': f"{request.user.first_name} {request.user.last_name}",
        'email': request.user.email,
        'username': request.user.username,
        'address': profile.address,
        'phone': profile.phone,  # Include the phone number
    })

@login_required
def edit_profile_view(request):
    user = request.user
    profile = CustomerProfile.objects.get(user=user)

    if request.method == 'POST':
        user_form = EditProfileForm(request.POST, instance=user)
        profile_form = EditCustomerProfileForm(request.POST, instance=profile)
        password_form = OptionalPasswordChangeForm(user, request.POST)

        if user_form.is_valid() and profile_form.is_valid() and password_form.is_valid():
            user_form.save()
            profile_form.save()
            if password_form.cleaned_data.get('new_password1'):  # Save password only if provided
                password_form.save()
                update_session_auth_hash(request, password_form.user)  # Prevent logout
            return redirect('profile')
    else:
        user_form = EditProfileForm(instance=user)
        profile_form = EditCustomerProfileForm(instance=profile)
        password_form = OptionalPasswordChangeForm(user)

    return render(request, 'edit_profile.html', {
        'user_form': user_form,
        'profile_form': profile_form,
        'password_form': password_form,
    })

@login_required
def cart(request):
    """
    View to display the user's cart. Ensures the user is logged in before accessing the cart.
    """
    cart_items = CartItem.objects.filter(user=request.user)  # Fetch cart items for the logged-in user
    cart_total = sum(item.product.price * item.quantity for item in cart_items)  # Calculate the total price
    return render(request, 'cart.html', {'cart_items': cart_items, 'cart_total': cart_total})

@login_required
def add_to_cart(request, product_id):
    """
    View to add a product to the user's cart. Ensures the user is logged in.
    """
    if request.method == "POST":
        product = get_object_or_404(Product, id=product_id)
        cart_item, created = CartItem.objects.get_or_create(
            user=request.user, product=product
        )
        if not created:
            # If the item already exists in the cart, increase the quantity
            cart_item.quantity += 1
            cart_item.save()
        return redirect('cart')  # Redirect to the cart page

@login_required
def update_cart(request, product_id):
    """
    View to update the quantity of a product in the user's cart. Ensures the user is logged in.
    """
    if request.method == "POST":
        cart_item = get_object_or_404(CartItem, user=request.user, product_id=product_id)
        quantity = int(request.POST.get("quantity", 1))
        if quantity > 0:
            cart_item.quantity = quantity
            cart_item.save()
        else:
            cart_item.delete()  # Remove the item if quantity is set to 0
    return redirect('cart')

@login_required
def remove_from_cart(request, product_id):
    """
    View to remove a product from the user's cart. Ensures the user is logged in.
    """
    if request.method == "POST":
        cart_item = get_object_or_404(CartItem, user=request.user, product_id=product_id)
        cart_item.delete()  # Remove the item from the cart
    return redirect('cart')

@login_required
def checkout(request):
    """
    View to display the checkout page. Ensures the user is logged in.
    """
    profile, created = CustomerProfile.objects.get_or_create(user=request.user)
    cart_items = CartItem.objects.filter(user=request.user)
    cart_total = sum(item.product.price * item.quantity for item in cart_items)

    return render(request, 'checkout.html', {
        'cart_items': cart_items,
        'cart_total': cart_total,
        'profile': profile,  # Pass the profile to the template
    })

@login_required
def place_order(request):
    """
    View to place an order. Ensures the user is logged in.
    """
    if request.method == "POST":
        # Retrieve form data
        full_name = request.POST.get("full_name")
        email = request.POST.get("email")
        address = request.POST.get("address")
        phone = request.POST.get("phone")

        # Process the order (example logic)
        cart_items = CartItem.objects.filter(user=request.user)
        if not cart_items.exists():
            return redirect('cart')  # Redirect to cart if it's empty

        # Create an order
        order = Order.objects.create(
            user=request.user,
            full_name=full_name,
            email=email,
            address=address,
            phone=phone,
            total=sum(item.product.price * item.quantity for item in cart_items),
        )

        # Add cart items to the order and clear the cart
        for item in cart_items:
            order.items.create(product=item.product, quantity=item.quantity)
            item.delete()

        return redirect('order_success')  # Redirect to a success page
    return redirect('checkout')

def order_success(request):
    return render(request, 'order_success.html')

class CustomPasswordResetView(auth_views.PasswordResetView):
    template_name = 'password_reset.html'

class CustomPasswordResetDoneView(auth_views.PasswordResetDoneView):
    template_name = 'password_reset_done.html'

class CustomPasswordResetConfirmView(auth_views.PasswordResetConfirmView):
    template_name = 'password_reset_confirm.html'

class CustomPasswordResetCompleteView(auth_views.PasswordResetCompleteView):
    template_name = 'password_reset_complete.html'