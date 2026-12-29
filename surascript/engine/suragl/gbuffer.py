"""
SuraGL Deferred Rendering G-Buffer & Framebuffer Management.
Manages Multiple Render Targets (MRT) FBO for Geometry/Raymarching pass
and intermediate post-processing HDR buffers.
"""

import ctypes
from typing import Tuple, List, Optional
import pyglet
from pyglet import gl


class GBuffer:
    """
    Deferred Rendering G-Buffer with 4 floating-point color targets + 24-bit depth:
    - Attachment 0: Albedo (RGB: Base Color / Glyph, A: Material ID)
    - Attachment 1: Normal (RGB: Surface Normal vector, A: Specular Mask)
    - Attachment 2: Position (RGB: World/View Position, A: Linear Depth)
    - Attachment 3: Material / PBR (R: Metallic, G: Roughness, B: Emission, A: AO)
    - Depth Attachment: Hardware Depth Buffer (GL_DEPTH_COMPONENT24)
    """

    def __init__(self, width: int, height: int):
        self.width = max(1, width)
        self.height = max(1, height)

        self.fbo = gl.GLuint()
        self.textures = (gl.GLuint * 4)()
        self.depth_texture = gl.GLuint()

        self._build_fbo()

    def _build_fbo(self):
        gl.glGenFramebuffers(1, ctypes.byref(self.fbo))
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, self.fbo)

        gl.glGenTextures(4, self.textures)
        attachments = (gl.GLenum * 4)(
            gl.GL_COLOR_ATTACHMENT0,
            gl.GL_COLOR_ATTACHMENT1,
            gl.GL_COLOR_ATTACHMENT2,
            gl.GL_COLOR_ATTACHMENT3
        )

        for i in range(4):
            gl.glBindTexture(gl.GL_TEXTURE_2D, self.textures[i])
            # RGBA16F provides high precision for HDR colors, normals, and coordinates
            gl.glTexImage2D(
                gl.GL_TEXTURE_2D, 0, gl.GL_RGBA16F,
                self.width, self.height, 0,
                gl.GL_RGBA, gl.GL_FLOAT, None
            )
            gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MIN_FILTER, gl.GL_LINEAR)
            gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MAG_FILTER, gl.GL_LINEAR)
            gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_S, gl.GL_CLAMP_TO_EDGE)
            gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_T, gl.GL_CLAMP_TO_EDGE)
            gl.glFramebufferTexture2D(
                gl.GL_FRAMEBUFFER, gl.GL_COLOR_ATTACHMENT0 + i,
                gl.GL_TEXTURE_2D, self.textures[i], 0
            )

        gl.glDrawBuffers(4, attachments)

        # 24-bit Hardware Depth Texture
        gl.glGenTextures(1, ctypes.byref(self.depth_texture))
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.depth_texture)
        gl.glTexImage2D(
            gl.GL_TEXTURE_2D, 0, gl.GL_DEPTH_COMPONENT24,
            self.width, self.height, 0,
            gl.GL_DEPTH_COMPONENT, gl.GL_FLOAT, None
        )
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MIN_FILTER, gl.GL_NEAREST)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MAG_FILTER, gl.GL_NEAREST)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_S, gl.GL_CLAMP_TO_EDGE)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_T, gl.GL_CLAMP_TO_EDGE)
        gl.glFramebufferTexture2D(
            gl.GL_FRAMEBUFFER, gl.GL_DEPTH_ATTACHMENT,
            gl.GL_TEXTURE_2D, self.depth_texture, 0
        )

        status = gl.glCheckFramebufferStatus(gl.GL_FRAMEBUFFER)
        if status != gl.GL_FRAMEBUFFER_COMPLETE:
            raise RuntimeError(f"SuraGL G-Buffer FBO initialization failed! Status: {status}")

        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, 0)
        gl.glBindTexture(gl.GL_TEXTURE_2D, 0)

    def bind_for_writing(self):
        """Binds G-Buffer FBO and sets viewport for geometry pass."""
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, self.fbo)
        gl.glViewport(0, 0, self.width, self.height)
        gl.glClearColor(0.0, 0.0, 0.0, 0.0)
        gl.glClear(gl.GL_COLOR_BUFFER_BIT | gl.GL_DEPTH_BUFFER_BIT)

    def bind_textures_for_reading(self, start_slot: int = 0):
        """Binds all 4 G-Buffer textures + depth to texture units starting from `start_slot`."""
        for i in range(4):
            gl.glActiveTexture(gl.GL_TEXTURE0 + start_slot + i)
            gl.glBindTexture(gl.GL_TEXTURE_2D, self.textures[i])

        gl.glActiveTexture(gl.GL_TEXTURE0 + start_slot + 4)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.depth_texture)

    def resize(self, new_width: int, new_height: int):
        """Resizes the G-Buffer textures if dimensions changed."""
        if new_width == self.width and new_height == self.height:
            return
        self.cleanup()
        self.width = max(1, new_width)
        self.height = max(1, new_height)
        self._build_fbo()

    def cleanup(self):
        """Releases GPU resources."""
        if self.fbo:
            gl.glDeleteFramebuffers(1, ctypes.byref(self.fbo))
        if self.textures:
            gl.glDeleteTextures(4, self.textures)
        if self.depth_texture:
            gl.glDeleteTextures(1, ctypes.byref(self.depth_texture))


class HDRBuffer:
    """Single or Ping-Pong RGBA16F FBO for HDR lighting and post-processing filters."""

    def __init__(self, width: int, height: int):
        self.width = max(1, width)
        self.height = max(1, height)
        self.fbo = gl.GLuint()
        self.texture = gl.GLuint()
        self._build()

    def _build(self):
        gl.glGenFramebuffers(1, ctypes.byref(self.fbo))
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, self.fbo)

        gl.glGenTextures(1, ctypes.byref(self.texture))
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.texture)
        gl.glTexImage2D(
            gl.GL_TEXTURE_2D, 0, gl.GL_RGBA16F,
            self.width, self.height, 0,
            gl.GL_RGBA, gl.GL_FLOAT, None
        )
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MIN_FILTER, gl.GL_LINEAR)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_MAG_FILTER, gl.GL_LINEAR)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_S, gl.GL_CLAMP_TO_EDGE)
        gl.glTexParameteri(gl.GL_TEXTURE_2D, gl.GL_TEXTURE_WRAP_T, gl.GL_CLAMP_TO_EDGE)

        gl.glFramebufferTexture2D(
            gl.GL_FRAMEBUFFER, gl.GL_COLOR_ATTACHMENT0,
            gl.GL_TEXTURE_2D, self.texture, 0
        )

        status = gl.glCheckFramebufferStatus(gl.GL_FRAMEBUFFER)
        if status != gl.GL_FRAMEBUFFER_COMPLETE:
            raise RuntimeError(f"SuraGL HDRBuffer FBO initialization failed! Status: {status}")

        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, 0)

    def bind_for_writing(self):
        gl.glBindFramebuffer(gl.GL_FRAMEBUFFER, self.fbo)
        gl.glViewport(0, 0, self.width, self.height)
        gl.glClearColor(0.0, 0.0, 0.0, 1.0)
        gl.glClear(gl.GL_COLOR_BUFFER_BIT)

    def bind_texture(self, slot: int = 0):
        gl.glActiveTexture(gl.GL_TEXTURE0 + slot)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.texture)

    def resize(self, new_width: int, new_height: int):
        if new_width == self.width and new_height == self.height:
            return
        self.cleanup()
        self.width = max(1, new_width)
        self.height = max(1, new_height)
        self._build()

    def cleanup(self):
        if self.fbo:
            gl.glDeleteFramebuffers(1, ctypes.byref(self.fbo))
        if self.texture:
            gl.glDeleteTextures(1, ctypes.byref(self.texture))
