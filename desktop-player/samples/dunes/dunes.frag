// Planetarium sample "dunes", desktop edition (16:9 canvas): layered dunes at dusk.
//
// The phone edition slides the dunes past each other as you swipe between launcher pages
// (uOffset). A desktop has no pages (uOffset stays at 0.5), so here the mouse does it, through
// uTilt. The shader does not use iTime: it is drawn again only when the tilt changes.
//
// Shadertoy style (only mainImage), so fragCoord and iResolution are in canvas pixels and a
// 21:9 screen crops the top and bottom of the canvas instead of stretching it.

float hash(float n) {
    return fract(sin(n * 91.345) * 4745.853);
}

float noise(float x) {
    float i = floor(x);
    float f = fract(x);
    float u = f * f * (3.0 - 2.0 * f);
    return mix(hash(i), hash(i + 1.0), u);
}

float ridge(float x) {
    return 0.6 * noise(x) + 0.3 * noise(x * 2.1 + 7.0) + 0.1 * noise(x * 4.3 + 19.0);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    float aspect = iResolution.x / iResolution.y;
    // uTilt is -1..1 at full tilt; the desktop player's mouse tilt reaches about 0.4 of that.
    float scroll = uTilt.x * 0.8;

    vec3 col = mix(vec3(0.98, 0.60, 0.40), vec3(0.15, 0.13, 0.36), smoothstep(0.25, 1.0, uv.y));

    // The sun right of centre and well above the bottom: desktop icons sit on the left, the
    // taskbar along the bottom.
    vec2 sun = vec2(0.62 - scroll * 0.01, 0.56);
    float d = length((uv - sun) * vec2(aspect, 1.0));
    col += vec3(1.0, 0.75, 0.45) * (1.0 - smoothstep(0.0, 0.45, d)) * 0.45;
    col = mix(col, vec3(1.0, 0.94, 0.78), 1.0 - smoothstep(0.070, 0.076, d));

    // Five ridges, far to near: nearer ones are darker, taller and move further. Longer and
    // gentler than on the phone, where the screen is a third as wide.
    for (int i = 0; i < 5; i++) {
        float k = float(i) / 4.0;
        float x = uv.x * aspect * mix(1.6, 0.7, k) + scroll * mix(0.15, 1.4, k) + float(i) * 13.7;
        float top = mix(0.42, 0.10, k) + ridge(x) * mix(0.08, 0.16, k);
        vec3 tint = mix(vec3(0.66, 0.38, 0.40), vec3(0.09, 0.05, 0.15), k);
        tint += vec3(0.10, 0.05, 0.02) * (1.0 - smoothstep(0.0, 0.05, top - uv.y));
        float mask = 1.0 - smoothstep(top - 0.003, top, uv.y);
        col = mix(col, tint, mask);
    }

    fragColor = vec4(col, 1.0);
}
