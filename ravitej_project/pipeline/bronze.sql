-- Raw files exactly as they arrived: every column stays a string.
CREATE OR REFRESH STREAMING TABLE bronze.bookings AS
SELECT *, _metadata.file_path AS source_file, current_timestamp() AS loaded_at
FROM STREAM read_files('/Volumes/ravitej_travel/landing/files/bookings/', format => 'csv', header => true, inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze.payments AS
SELECT *, _metadata.file_path AS source_file, current_timestamp() AS loaded_at
FROM STREAM read_files('/Volumes/ravitej_travel/landing/files/payments/', format => 'csv', header => true, inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze.cancellations AS
SELECT *, _metadata.file_path AS source_file, current_timestamp() AS loaded_at
FROM STREAM read_files('/Volumes/ravitej_travel/landing/files/cancellations/', format => 'csv', header => true, inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze.customers AS
SELECT *, _metadata.file_path AS source_file, current_timestamp() AS loaded_at
FROM STREAM read_files('/Volumes/ravitej_travel/landing/files/customers/', format => 'csv', header => true, inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze.hotels AS
SELECT *, _metadata.file_path AS source_file, current_timestamp() AS loaded_at
FROM STREAM read_files('/Volumes/ravitej_travel/landing/files/hotels/', format => 'csv', header => true, inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze.flights AS
SELECT *, _metadata.file_path AS source_file, current_timestamp() AS loaded_at
FROM STREAM read_files('/Volumes/ravitej_travel/landing/files/flights/', format => 'csv', header => true, inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze.room_rates AS
SELECT *, _metadata.file_path AS source_file, current_timestamp() AS loaded_at
FROM STREAM read_files('/Volumes/ravitej_travel/landing/files/room_rates/', format => 'csv', header => true, inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze.reviews AS
SELECT *, _metadata.file_path AS source_file, current_timestamp() AS loaded_at
FROM STREAM read_files('/Volumes/ravitej_travel/landing/files/reviews/', format => 'csv', header => true, inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze.support_tickets AS
SELECT *, _metadata.file_path AS source_file, current_timestamp() AS loaded_at
FROM STREAM read_files('/Volumes/ravitej_travel/landing/files/support_tickets/', format => 'csv', header => true, inferColumnTypes => false);

CREATE OR REFRESH STREAMING TABLE bronze.searches AS
SELECT *, _metadata.file_path AS source_file, current_timestamp() AS loaded_at
FROM STREAM read_files('/Volumes/ravitej_travel/landing/files/searches/', format => 'json', inferColumnTypes => false);
