// Chunky pixel stars that twinkle in the upper sky: the desktop edition of the phone pack's
// twinkle.frag, for its 16:9 canvas. Meant for "blend": "add" and a low render scale.
float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    // 160 cells across the canvas: three of the artwork's pixels (4 px each) per star, the same
    // size on screen as on the phone.
    float cells = 160.0;
    vec2 grid = floor(fragCoord / iResolution.x * cells);
    float rows = cells * iResolution.y / iResolution.x;

    float star = step(0.993, hash(grid));
    float phase = hash(grid + 17.0) * 6.2831;
    float speed = 0.5 + hash(grid + 5.0) * 1.6;
    float level = floor((0.5 + 0.5 * sin(iTime * speed + phase)) * 4.0) / 3.0;

    // Only the upper sky: the horizon is at 26% of the canvas from the bottom, the eave at 87%.
    float sky = smoothstep(0.50, 0.66, grid.y / rows);

    vec3 color = vec3(0.85, 0.92, 1.0) * star * clamp(level, 0.0, 1.0) * sky * 0.85;
    fragColor = vec4(color, 0.0);
}
