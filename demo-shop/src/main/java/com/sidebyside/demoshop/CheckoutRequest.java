package com.sidebyside.demoshop;

import java.math.BigDecimal;
import java.util.List;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.PositiveOrZero;

/*
A record is a small class that can't change after it's created. 
Java writes the constructor, getter, equals, hashCode and toString for you. 
*/

/*
    @NotEmpty List<...> itemPrices
    The single field. @NotEmpty is written before the List, 
    so it checks the list: a missing list (null) or [] is rejected.

    List<@PositiveOrZero BigDecimal>	
    This annotation is inside the < >, so it checks each price in the list. 
    [40, -5] is rejected because of the -5.
*/

public record CheckoutRequest(@NotEmpty List<@PositiveOrZero BigDecimal> itemPrices) {
}
