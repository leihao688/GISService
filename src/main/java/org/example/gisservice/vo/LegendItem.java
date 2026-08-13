package org.example.gisservice.vo;

import lombok.AllArgsConstructor;
import lombok.Data;
import lombok.NoArgsConstructor;

@Data
@NoArgsConstructor
@AllArgsConstructor
public class LegendItem {
    /** 颜色（#RRGGBB） */
    private String color;
    /** 文本标签 */
    private String label;
    /** 数值范围（如 "1608 - 1610 mm"） */
    private String range;
}
