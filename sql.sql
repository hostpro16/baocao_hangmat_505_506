-- Xóa bảng tạm nếu đã tồn tại
IF OBJECT_ID('tempdb..#Orders2025') IS NOT NULL DROP TABLE #Orders2025;
IF OBJECT_ID('tempdb..#Pick2025') IS NOT NULL DROP TABLE #Pick2025;



-- Bước 1: Tạo bảng tạm cho đơn đặt
SELECT 
    order_id,
    CAST(date_added AS date) AS datum,
    CAST(total AS int) AS total
INTO #Orders2025
FROM [TDE Web].[dbo].[orderdetail]
WHERE order_status_id <> 7
  AND YEAR(CAST(date_added AS datetime)) = 2025
  AND MONTH(CAST(date_added AS datetime)) BETWEEN 1 AND 10;




-- Bước 2: Tạo bảng tạm cho dữ liệu nhặt tiền (thêm TRY_CAST để xử lý lỗi)
SELECT 
    payment_number,
    payment_amount,
    order_number,
    CAST(datum AS date) AS datum,
    cash_no
INTO #Pick2025
FROM (

    SELECT 
        d_h.payment_number, 
        d_h.payment_amount, 
        n_h.order_number, 
        d_h.datum AS datum,     -- ✅ đặt alias rõ ràng
        n_h.cash_no
    FROM [192.168.0.10,1435].[SQLTamda].[dbo].[kasa_no_history] n_h
    INNER JOIN [192.168.0.10,1435].[SQLTamda].[dbo].[kasa_no_detail_history] d_h
        ON n_h.id = d_h.kasa_no_id
    WHERE YEAR(CAST(n_h.date_added AS datetime)) = 2025

    UNION ALL

    SELECT 
        d.payment_number, 
        d.payment_amount, 
        n.order_number, 
        d.datum AS datum,       -- ✅ alias luôn ở đây
        n.cash_no
    FROM [192.168.0.10,1435].[SQLTamda].[dbo].[kasa_no] n
    INNER JOIN [192.168.0.10,1435].[SQLTamda].[dbo].[kasa_no_detail] d
        ON n.id = d.kasa_no_id
    WHERE YEAR(CAST(n.date_added AS datetime)) = 2025
) AS t;



-- Bước 3: Tổng hợp với payment_number gộp bằng FOR XML PATH
SELECT 
    o.order_id,
    o.datum,
    o.total AS order_total,
    SUM(ISNULL(p.payment_amount, 0)) AS pick_total,


    STUFF((
        SELECT ',' + CAST(p2.payment_number AS NVARCHAR(50))  -- Ép kiểu rõ ràng
        FROM #Pick2025 p2
        WHERE p2.order_number = o.order_id
        FOR XML PATH(''), TYPE
    ).value('.', 'NVARCHAR(MAX)'), 1, 1, '') AS payment_numbers,

	
    STUFF((
        SELECT ',' + CAST(p3.datum AS NVARCHAR(50))  -- Ép kiểu rõ ràng
        FROM #Pick2025 p3
        WHERE p3.order_number = o.order_id
        FOR XML PATH(''), TYPE
    ).value('.', 'NVARCHAR(MAX)'), 1, 1, '') AS datum_nos,


	    STUFF((
        SELECT ',' + CAST(p4.cash_no AS NVARCHAR(50))  -- Ép kiểu rõ ràng
        FROM #Pick2025 p4
        WHERE p4.order_number = o.order_id
        FOR XML PATH(''), TYPE
    ).value('.', 'NVARCHAR(MAX)'), 1, 1, '') AS cash_nos

FROM #Orders2025 o
LEFT JOIN #Pick2025 p
    ON p.order_number = o.order_id
GROUP BY 
    o.order_id,
    o.datum,
    o.total
Having  SUM(ISNULL(p.payment_amount, 0)) > 0
ORDER BY o.datum;





