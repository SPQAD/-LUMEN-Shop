def cart_summary(request):
    cart=request.session.get("cart",{})
    return {"cart_count":sum(q for q in cart.values() if isinstance(q,int) and q>0)}
