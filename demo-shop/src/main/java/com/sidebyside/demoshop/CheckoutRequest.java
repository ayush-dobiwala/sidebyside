package com.sidebyside.demoshop;

import java.math.BigDecimal;
import java.util.List;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.PositiveOrZero;
import jakarta.validation.constraints.NotNull;

public record CheckoutRequest(@NotEmpty List<@PositiveOrZero @NotNull BigDecimal> itemPrices) {
}
