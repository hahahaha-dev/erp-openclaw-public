package com.motorparts.service.impl;

import com.motorparts.entity.*;
import com.motorparts.mapper.*;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.*;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;
import java.math.BigDecimal;
import java.time.*;
import java.util.List;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class OrderHeaderUpdateTest {
    @Mock PurchaseOrderMapper mapper;
    @Mock OrderDetailMapper details;
    @InjectMocks PurchaseOrderServiceImpl service;

    @Test void changingDeliveryKeepsOrderIdentityCreationTimeAndDetailRows() {
        ReflectionTestUtils.setField(service, "baseMapper", mapper);
        PurchaseOrder original = new PurchaseOrder();
        original.setId(184L); original.setOrderNumber("PO20261127813");
        original.setStatus(1); original.setTotalAmount(new BigDecimal("320"));
        original.setOrderTime(LocalDateTime.of(2026,11,27,22,29,37));
        original.setCreateTime(original.getOrderTime()); original.setDeleted(0);
        OrderDetail old = OrderDetail.builder().id(636L).orderId(184L).partId(65L).quantity(10).unitPrice(new BigDecimal("32")).build();
        PurchaseOrderWithDetails patch = new PurchaseOrderWithDetails();
        patch.setId(184L); patch.setExpectedDeliveryDate(LocalDate.of(2026,12,11));
        OrderDetailWithPart line = new OrderDetailWithPart();
        line.setPartId(65L); line.setQuantity(10); line.setUnitPrice(new BigDecimal("32.00"));
        patch.setOrderDetail(List.of(line));
        when(mapper.selectById(184L)).thenReturn(original);
        when(details.selectList(any())).thenReturn(List.of(old));
        when(mapper.updateById(any())).thenReturn(1);
        assertTrue(service.updateById(patch));
        verify(mapper).updateById(patch);
        verify(mapper, never()).physicalDeleteById(any());
        verify(mapper, never()).insert(any());
        verify(details, never()).physicalDeleteByOrderId(any());
        verify(details, never()).insert(any());
        assertEquals(original.getOrderNumber(), patch.getOrderNumber());
        assertEquals(original.getCreateTime(), patch.getCreateTime());
        assertEquals(original.getOrderTime(), patch.getOrderTime());
        assertEquals(original.getTotalAmount(), patch.getTotalAmount());
        assertEquals(original.getStatus(), patch.getStatus());
    }
}
