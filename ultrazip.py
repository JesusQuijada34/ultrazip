import os
import zipfile
import tarfile
import argparse
import time
from pathlib import Path
from tqdm import tqdm
import colorama
from colorama import Fore, Back, Style

# Inicializar colorama
colorama.init(autoreset=True)


class ConsoleCompressor:
    def __init__(self):
        self.version = "1.0.0"
        self.supported_formats = ['.zip', '.tar', '.tar.gz', '.tar.bz2']
    def print_banner(self):
        """Muestra un banner atractivo"""
        print(Fore.CYAN + r"""╦ ╦┌─┐┌─┐┬┌─ ~~~~~ ~~~ ##
║║║├┤ ├─┤├┴┐ Ultra ZIP V1
╚╩╝└─┘┴ ┴┴ ┴ UNA HERRAMIENTA DE ARCHIVOS COMPRIMIDOS""" + Style.RESET_ALL)

    def print_help(self):
        """Muestra la ayuda de uso"""
        print(Fore.YELLOW + "\nUso: ultrazip/.py [OPCIONES] [ARCHIVOS...]" + Style.RESET_ALL)
        print(Fore.CYAN + "\nOpciones:" + Style.RESET_ALL)
        print("  -c, --comprimir     Comprimir archivos/carpetas")
        print("  -d, --descomprimir  Descomprimir archivo")
        print("  -o, --output        Nombre del archivo de salida")
        print("  -f, --format        Formato de compresión (zip, tar, tar.gz, tar.bz2)")
        print("  -l, --list          Listar contenido de archivo comprimido")
        print("  -h, --help          Mostrar esta ayuda")
        print(Fore.CYAN + "\nEjemplos:" + Style.RESET_ALL)
        print("  python ultrazip/.py -c archivo1.txt archivo2.txt -o mis_archivos.zip")
        print("  python ultrazip/.py -d archivo_comprimido.zip -o carpeta_destino")
        print("  python ultrazip/.py -l archivo_comprimido.zip")
        print(Fore.CYAN + "\nFormatos soportados: " + ", ".join(self.supported_formats) + Style.RESET_ALL)

    def comprimir(self, archivos, output, formato='zip'):
        """Comprime archivos o carpetas"""
        try:
            # Verificar que los archivos existan
            for archivo in archivos:
                if not os.path.exists(archivo):
                    print(Fore.RED + f"Error: El archivo '{archivo}' no existe." + Style.RESET_ALL)
                    return False

            # Añadir extensión si no tiene
            if not any(output.endswith(ext) for ext in self.supported_formats):
                output += f'.{formato}' if formato != 'tar.gz' and formato != 'tar.bz2' else f'.{formato}'

            print(Fore.BLUE + f"\nComprimiendo {len(archivos)} archivo(s) a {output}..." + Style.RESET_ALL)

            # Calcular tamaño total para la barra de progreso
            total_size = 0
            for archivo in archivos:
                if os.path.isfile(archivo):
                    total_size += os.path.getsize(archivo)
                else:
                    for root, dirs, files in os.walk(archivo):
                        for file in files:
                            total_size += os.path.getsize(os.path.join(root, file))

            # Crear archivo comprimido según el formato
            if formato == 'zip':
                with zipfile.ZipFile(output, 'w', zipfile.ZIP_DEFLATED) as zipf:
                    with tqdm(total=total_size, unit='B', unit_scale=True, desc=Fore.GREEN + "Progreso" + Style.RESET_ALL) as pbar:
                        for archivo in archivos:
                            if os.path.isfile(archivo):
                                zipf.write(archivo)
                                pbar.update(os.path.getsize(archivo))
                            else:
                                for root, dirs, files in os.walk(archivo):
                                    for file in files:
                                        path = os.path.join(root, file)
                                        zipf.write(path, os.path.relpath(path, os.path.dirname(archivo)))
                                        pbar.update(os.path.getsize(path))

            elif formato in ['tar', 'tar.gz', 'tar.bz2']:
                mode = 'w'
                if formato == 'tar.gz':
                    mode += ':gz'
                elif formato == 'tar.bz2':
                    mode += ':bz2'

                with tarfile.open(output, mode) as tar:
                    with tqdm(total=total_size, unit='B', unit_scale=True, desc=Fore.GREEN + "Progreso" + Style.RESET_ALL) as pbar:
                        for archivo in archivos:
                            if os.path.isfile(archivo):
                                tar.add(archivo)
                                pbar.update(os.path.getsize(archivo))
                            else:
                                for root, dirs, files in os.walk(archivo):
                                    for file in files:
                                        path = os.path.join(root, file)
                                        tar.add(path, arcname=os.path.relpath(path, os.path.dirname(archivo)))
                                        pbar.update(os.path.getsize(path))

            # Mostrar información del resultado
            output_size = os.path.getsize(output)
            ratio = (1 - (output_size / total_size)) * 100 if total_size > 0 else 0

            print(Fore.GREEN + f"\n✓ Compresión completada!" + Style.RESET_ALL)
            print(Fore.CYAN + f"  Archivo: {output}" + Style.RESET_ALL)
            print(Fore.CYAN + f"  Tamaño original: {self._formatear_tamano(total_size)}" + Style.RESET_ALL)
            print(Fore.CYAN + f"  Tamaño comprimido: {self._formatear_tamano(output_size)}" + Style.RESET_ALL)
            print(Fore.CYAN + f"  Ratio de compresión: {ratio:.2f}%" + Style.RESET_ALL)

            return True

        except Exception as e:
            print(Fore.RED + f"\n✗ Error durante la compresión: {str(e)}" + Style.RESET_ALL)
            return False

    def descomprimir(self, archivo, destino=None):
        """Descomprime un archivo"""
        try:
            if not os.path.exists(archivo):
                print(Fore.RED + f"Error: El archivo '{archivo}' no existe." + Style.RESET_ALL)
                return False

            # Determinar destino
            if destino is None:
                destino = os.path.splitext(archivo)[0]
                if destino.endswith('.tar'):
                    destino = os.path.splitext(destino)[0]

            os.makedirs(destino, exist_ok=True)

            print(Fore.BLUE + f"\nDescomprimiendo {archivo} a {destino}..." + Style.RESET_ALL)

            # Descomprimir según el formato
            if archivo.endswith('.zip'):
                with zipfile.ZipFile(archivo, 'r') as zipf:
                    # Calcular tamaño total para la barra de progreso
                    total_size = sum(f.file_size for f in zipf.infolist())

                    with tqdm(total=total_size, unit='B', unit_scale=True, desc=Fore.GREEN + "Progreso" + Style.RESET_ALL) as pbar:
                        for member in zipf.infolist():
                            zipf.extract(member, destino)
                            pbar.update(member.file_size)

            elif any(archivo.endswith(ext) for ext in ['.tar', '.tar.gz', '.tar.bz2']):
                mode = 'r'
                if archivo.endswith('.tar.gz'):
                    mode += ':gz'
                elif archivo.endswith('.tar.bz2'):
                    mode += ':bz2'

                with tarfile.open(archivo, mode) as tar:
                    # Calcular tamaño total para la barra de progreso
                    total_size = sum(member.size for member in tar.getmembers() if member.isfile())

                    with tqdm(total=total_size, unit='B', unit_scale=True, desc=Fore.GREEN + "Progreso" + Style.RESET_ALL) as pbar:
                        for member in tar.getmembers():
                            tar.extract(member, destino)
                            if member.isfile():
                                pbar.update(member.size)

            print(Fore.GREEN + f"\n✓ Descompresión completada!" + Style.RESET_ALL)
            print(Fore.CYAN + f"  Contenido extraído a: {destino}" + Style.RESET_ALL)

            return True

        except Exception as e:
            print(Fore.RED + f"\n✗ Error durante la descompresión: {str(e)}" + Style.RESET_ALL)
            return False

    def listar(self, archivo):
        """Lista el contenido de un archivo comprimido"""
        try:
            if not os.path.exists(archivo):
                print(Fore.RED + f"Error: El archivo '{archivo}' no existe." + Style.RESET_ALL)
                return False

            print(Fore.BLUE + f"\nContenido de {archivo}:" + Style.RESET_ALL)

            if archivo.endswith('.zip'):
                with zipfile.ZipFile(archivo, 'r') as zipf:
                    total_size = 0
                    print(Fore.YELLOW + "  Fecha       Hora     Tamaño   Nombre" + Style.RESET_ALL)
                    print(Fore.YELLOW + "  ---------- -------- -------- -------------------------" + Style.RESET_ALL)

                    for info in zipf.infolist():
                        fecha = f"{info.date_time[0]:04d}-{info.date_time[1]:02d}-{info.date_time[2]:02d}"
                        hora = f"{info.date_time[3]:02d}:{info.date_time[4]:02d}"
                        tamaño = self._formatear_tamano(info.file_size, alineado=True)
                        print(f"  {fecha} {hora} {tamaño} {info.filename}")
                        total_size += info.file_size

                    print(Fore.YELLOW + "  ---------- -------- -------- -------------------------" + Style.RESET_ALL)
                    print(f"  {''} {''} {self._formatear_tamano(total_size, alineado=True)} {len(zipf.infolist())} archivo(s)")

            elif any(archivo.endswith(ext) for ext in ['.tar', '.tar.gz', '.tar.bz2']):
                mode = 'r'
                if archivo.endswith('.tar.gz'):
                    mode += ':gz'
                elif archivo.endswith('.tar.bz2'):
                    mode += ':bz2'

                with tarfile.open(archivo, mode) as tar:
                    total_size = 0
                    print(Fore.YELLOW + "  Permisos      Propietario   Tamaño   Fecha       Nombre" + Style.RESET_ALL)
                    print(Fore.YELLOW + "  ---------- -------------- -------- ---------- -------------------------" + Style.RESET_ALL)

                    for member in tar.getmembers():
                        permisos = oct(member.mode)[-3:]
                        propietario = f"{member.uid}/{member.gid}"
                        tamaño = self._formatear_tamano(member.size, alineado=True) if member.isfile() else "       -"
                        fecha = time.strftime("%Y-%m-%d", time.gmtime(member.mtime))
                        tipo = "/" if member.isdir() else ""
                        print(f"  {permisos}      {propietario:12} {tamaño} {fecha} {member.name}{tipo}")

                        if member.isfile():
                            total_size += member.size

                    print(Fore.YELLOW + "  ---------- -------------- -------- ---------- -------------------------" + Style.RESET_ALL)
                    print(f"  {''} {''} {self._formatear_tamano(total_size, alineado=True)} {len(tar.getmembers())} elemento(s)")

            return True

        except Exception as e:
            print(Fore.RED + f"\n✗ Error al listar el archivo: {str(e)}" + Style.RESET_ALL)
            return False

    def _formatear_tamano(self, bytes, alineado=False):
        """Formatea el tamaño en bytes a una representación legible"""
        if bytes == 0:
            return "     0 B" if alineado else "0 B"

        unidades = ['B', 'KB', 'MB', 'GB']
        idx = 0
        tamaño = float(bytes)

        while tamaño >= 1024 and idx < len(unidades) - 1:
            tamaño /= 1024
            idx += 1

        if alineado:
            if idx == 0:  # Bytes
                return f"{int(tamaño):6d} B"
            elif idx == 1:  # KB
                return f"{tamaño:6.1f} KB"
            else:  # MB o GB
                return f"{tamaño:6.1f} {unidades[idx]}"
        else:
            return f"{tamaño:.1f} {unidades[idx]}"

def main():
    compresor = ConsoleCompressor()
    compresor.print_banner()

    parser = argparse.ArgumentParser(description="Herramienta de compresión/descompresión", add_help=False)
    parser.add_argument('-c', '--comprimir', nargs='+', help='Archivos a comprimir')
    parser.add_argument('-d', '--descomprimir', help='Archivo a descomprimir')
    parser.add_argument('-o', '--output', help='Archivo de salida')
    parser.add_argument('-f', '--format', choices=['zip', 'tar', 'tar.gz', 'tar.bz2'], default='zip', help='Formato de compresión')
    parser.add_argument('-l', '--list', help='Listar contenido de archivo comprimido')
    parser.add_argument('-h', '--help', action='store_true', help='Mostrar ayuda')

    args = parser.parse_args()

    if args.help or (not args.comprimir and not args.descomprimir and not args.list):
        compresor.print_help()
        return

    if args.comprimir:
        output = args.output if args.output else "comprimido"
        compresor.comprimir(args.comprimir, output, args.format)

    elif args.descomprimir:
        compresor.descomprimir(args.descomprimir, args.output)

    elif args.list:
        compresor.listar(args.list)

if __name__ == "__main__":
    main()
