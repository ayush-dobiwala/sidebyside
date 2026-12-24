package com.sidebyside.demoshop;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.math.BigDecimal;
import java.util.List;

import org.junit.jupiter.api.Test;

class DiscountServiceTest {

    private final DiscountService discountService = new DiscountService();

    @Test
    void noDiscountBelowThreshold() {
        CheckoutRequest request = new CheckoutRequest(List.of(new BigDecimal("50.00")));

        CheckoutResponse response = discountService.calculate(request);

        assertEquals(new BigDecimal("50.00"), response.subtotal());
        assertEquals(new BigDecimal("0.00"), response.discount());
        assertEquals(new BigDecimal("50.00"), response.total());
    }

    @Test
    void tenPercentDiscountAboveThreshold() {
        CheckoutRequest request = new CheckoutRequest(List.of(new BigDecimal("150.00")));

        CheckoutResponse response = discountService.calculate(request);

        assertEquals(new BigDecimal("150.00"), response.subtotal());
        assertEquals(new BigDecimal("15.00"), response.discount());
        assertEquals(new BigDecimal("135.00"), response.total());
    }
}