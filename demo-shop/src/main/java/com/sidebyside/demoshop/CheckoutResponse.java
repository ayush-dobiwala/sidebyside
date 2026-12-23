package com.sidebyside.demoshop;

import java.math.BigDecimal;

public record CheckoutResponse(
        BigDecimal subtotal,
        BigDecimal discount,
        BigDecimal total) {
}
