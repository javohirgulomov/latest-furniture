from django.db.models import Q
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView

from products.models import Product, ProductCategory, ProductTag, ProductColor, Manufacture


class ProductListView(ListView):
    model = Product
    template_name = 'products/products-list.html'
    context_object_name = 'products'

    def get_queryset(self):
        queryset = Product.objects.filter(is_active=True)

        manufacture = self.request.GET.get('manufacture')
        tag = self.request.GET.get('tag')
        color = self.request.GET.get('color')
        q = self.request.GET.get('q')
        ordering = self.request.GET.get('ordering')
        if q:
            queryset = queryset.filter(Q(name__icontains=q))

        if manufacture:
            queryset = queryset.filter(manufacture__id=int(manufacture))
        if tag:
            queryset = queryset.filter(tags__id=int(tag))
        if color:
            queryset = queryset.filter(colors__id=int(color))

        if ordering in ['name', '-name', 'price_uzs', '-price_uzs']:
            queryset = queryset.order_by(ordering)

        return queryset.distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = ProductCategory.objects.filter(is_active=True)
        context['tags'] = ProductTag.objects.all()
        context['colors'] = ProductColor.objects.all()
        context['manufactures'] = Manufacture.objects.filter(is_active=True)
        return context


class ProductDetailView(DetailView):
    model = Product
    template_name = 'products/product-detail.html'
    context_object_name = 'product'

    def get_queryset(self):
        return Product.objects.filter(is_active=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        product = self.get_object()

        context['related_products'] = Product.objects.filter(
            is_active=True,
            categories__in=product.categories.all()
        ).exclude(id=product.id).distinct()[:3]

        context['best_sellers'] = Product.objects.filter(
            is_active=True,
            is_featured=True
        ).exclude(id=product.id)[:3]

        context['tags'] = ProductTag.objects.all()

        context['categories'] = ProductCategory.objects.filter(
            is_active=True,
            parent=None
        )

        return context


def add_or_remove_from_cart(request, pk):
    cart = request.session.get('cart', {})

    # if old cart was a list, reset it to empty dict
    if isinstance(cart, list):
        cart = {}

    pk = str(pk)

    if pk in cart:
        del cart[pk]
    else:
        quantity = int(request.POST.get('quantity', 1))
        color_id = request.POST.get('color', None)
        cart[pk] = {
            'quantity': quantity,
            'color': color_id
        }

    request.session['cart'] = cart
    next_url = request.GET.get('next', reverse_lazy('products:list'))
    return redirect(next_url)


def add_or_remove_from_wishlist(request, pk):
    wishlist = request.session.get('wishlist', [])

    if pk in wishlist:
        wishlist.remove(pk)
    else:
        wishlist.append(pk)

    request.session['wishlist'] = wishlist

    next_url = request.GET.get('next', reverse_lazy('products:list'))
    return redirect(next_url)

def cart_view(request):
    cart = request.session.get('cart', {})

    cart_items = []
    total = 0

    for product_id, item in cart.items():
        try:
            product = Product.objects.get(pk=int(product_id), is_active=True)
            quantity = item['quantity']
            color_id = item.get('color')
            color = None
            if color_id:
                try:
                    from products.models import ProductColor
                    color = ProductColor.objects.get(pk=int(color_id))
                except:
                    pass

            price = product.discount_price_usd if product.has_discount else product.price_usd
            item_total = price * quantity
            total += item_total

            cart_items.append({
                'product': product,
                'quantity': quantity,
                'color': color,
                'item_total': item_total,
            })
        except Product.DoesNotExist:
            pass

    context = {
        'cart_items': cart_items,
        'total': total,
    }
    return render(request, 'products/cart.html', context)
