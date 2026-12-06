-- Legend of ESA WorldCover (the product proposed in docs/data/Data_Resources_Report.md).
-- This is a CLASSIFICATION TABLE, not raster data. Load it only if the land-cover
-- raster really is ESA WorldCover; otherwise replace it with the legend of the
-- product that was actually imported. Pixel value = class code in WorldCover.

INSERT INTO landcover_classes (class_code, pixel_value, class_name, description, color_hex, source_name, source_date) VALUES
 (10,  10,  'Tree cover',              'Land covered by trees, with a canopy of more than 10% and area above 0.5 ha.', '#006400', 'ESA WorldCover legend', NULL),
 (20,  20,  'Shrubland',               'Land dominated by woody plants lower than about 5 m.',                          '#FFBB22', 'ESA WorldCover legend', NULL),
 (30,  30,  'Grassland',               'Land dominated by natural grasses and herbaceous plants.',                      '#FFFF4C', 'ESA WorldCover legend', NULL),
 (40,  40,  'Cropland',                'Land used for annual or perennial agricultural crops.',                         '#F096FF', 'ESA WorldCover legend', NULL),
 (50,  50,  'Built-up',                'Land covered by buildings, roads and other man-made structures.',               '#FA0000', 'ESA WorldCover legend', NULL),
 (60,  60,  'Bare / sparse vegetation','Land with little or no vegetation (bare soil, rock, sand).',                     '#B4B4B4', 'ESA WorldCover legend', NULL),
 (70,  70,  'Snow and ice',            'Land covered by permanent snow and glaciers.',                                  '#F0F0F0', 'ESA WorldCover legend', NULL),
 (80,  80,  'Permanent water bodies',  'Areas covered by water throughout the year (lakes, rivers, reservoirs).',       '#0064C8', 'ESA WorldCover legend', NULL),
 (90,  90,  'Herbaceous wetland',      'Land with herbaceous vegetation that is regularly flooded.',                    '#0096A0', 'ESA WorldCover legend', NULL),
 (95,  95,  'Mangroves',               'Tidal forests of salt-tolerant trees in coastal zones.',                        '#00CF75', 'ESA WorldCover legend', NULL),
 (100, 100, 'Moss and lichen',         'Land dominated by moss and lichen.',                                            '#FAE6A0', 'ESA WorldCover legend', NULL)
ON CONFLICT (class_code) DO NOTHING;
