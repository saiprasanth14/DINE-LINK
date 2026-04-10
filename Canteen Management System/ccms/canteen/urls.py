from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
   
    path('admin-login/', views.admin_login_view, name='admin_login'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('logout/', views.logout_view, name='logout'),
    path('add-staff/', views.add_staff, name='add_staff'),

 path('delete-staff/<int:id>/', views.delete_staff, name='delete_staff'),
     path('add-food/', views.add_food, name='add_food'),
    path('delete-food/<int:id>/', views.delete_food, name='delete_food'),
    path('staff-login/', views.staff_login_view, name='staff_login'),
    path('staff-dashboard/', views.staff_dashboard, name='staff_dashboard'),
    path('staff/order/accept/<int:id>/', views.accept_order, name="accept_order"),
    path('staff/order/reject/<int:id>/', views.reject_order, name="reject_order"),
path('staff/complete/<int:id>/', views.prepare_order, name='prepare_order'),

    path('staff/stock/update/<int:id>/', views.update_stock, name="update_stock"),
       path('register/', views.register_user, name='register'),
         path('user-dashboard/', views.user_dashboard, name='user_dashboard'),
         path('login/', views.user_login, name='user_login'),
          path('place-order/', views.place_order, name='place_order'),
    path('add-to-cart/<int:food_id>/',views.add_to_cart, name='add_to_cart'),
    path('update-cart/', views.update_cart, name='update_cart'),
    path('clear-cart/', views.clear_cart, name='clear_cart'),
    path('add-money/', views.add_money, name='add_money'),
    path('submit-feedback/<int:order_id>/', views.submit_feedback, name='submit_feedback'),
   

]