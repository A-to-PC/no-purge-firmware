# Run a configured shell command from gcode.
#
# [gcode_shell_command <name>]
# command: /path/to/script arg arg      (required; split on whitespace, no shell)
# timeout: 600.                         (seconds; the command is killed after)
# verbose: True                         (echo the command's output to the console)
#
# RUN_SHELL_COMMAND CMD=<name> [PARAMS=...] appends PARAMS (whitespace-split)
# and runs it. The reactor is not blocked: the command runs in a thread and
# its output is fed back through the reactor a line at a time as it is
# written, so a long `apk upgrade` neither starves the MCU watchdog nor goes
# silent until it ends.
#
# No shell is involved anywhere: the command line is an argv, so printer.cfg
# content can never smuggle `;` or backticks into a root shell. What a command
# can do is bounded by what the named script does.
import logging
import shlex
import subprocess
import threading


class ShellCommand:
    def __init__(self, config):
        self.printer = config.get_printer()
        self.name = config.get_name().split(None, 1)[-1]
        self.gcode = self.printer.lookup_object('gcode')
        cmd = config.get('command')
        self.command = shlex.split(cmd)
        if not self.command:
            raise config.error("gcode_shell_command %s: empty command"
                               % (self.name,))
        self.timeout = config.getfloat('timeout', 600., above=0.)
        self.verbose = config.getboolean('verbose', True)
        self.proc_lock = threading.Lock()
        self.gcode.register_mux_command(
            'RUN_SHELL_COMMAND', 'CMD', self.name,
            self.cmd_RUN_SHELL_COMMAND,
            desc="Run the configured shell command")

    def _respond(self, msg):
        # Called from the worker thread: route through the reactor so the
        # response is emitted on klippy's own thread.
        reactor = self.printer.get_reactor()
        reactor.register_async_callback(
            (lambda e, m=msg: self.gcode.respond_info(m)))

    def _run(self, argv):
        try:
            proc = subprocess.Popen(argv, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT)
        except OSError as e:
            logging.exception("gcode_shell_command %s: exec failed", self.name)
            self._respond("%s: failed to start: %s" % (self.name, e))
            return
        timer = threading.Timer(self.timeout, proc.kill)
        timer.start()
        # Line by line as the command writes them, not all at the end: an
        # update install reports each package as it goes, and the touchscreen
        # draws its progress bar from those lines.
        try:
            for raw in iter(proc.stdout.readline, b''):
                if self.verbose:
                    self._respond(raw.decode(errors='replace').rstrip('\r\n'))
            proc.wait()
        finally:
            timer.cancel()
        if proc.returncode:
            self._respond("%s: exited %d" % (self.name, proc.returncode))

    def cmd_RUN_SHELL_COMMAND(self, gcmd):
        params = gcmd.get('PARAMS', '')
        argv = self.command + shlex.split(params)
        if not self.proc_lock.acquire(False):
            raise gcmd.error("%s is already running" % (self.name,))
        try:
            t = threading.Thread(target=self._run_locked, args=(argv,))
            t.daemon = True
            t.start()
        except Exception:
            self.proc_lock.release()
            raise

    def _run_locked(self, argv):
        try:
            self._run(argv)
        finally:
            self.proc_lock.release()


def load_config_prefix(config):
    return ShellCommand(config)
